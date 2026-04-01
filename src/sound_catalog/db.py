"""ChromaDB wrapper — persistent vector store for Sound Catalog.

Provides a "sound-catalog" collection with multilingual embeddings
(paraphrase-multilingual-MiniLM-L12-v2) and cosine distance.
Supports upsert (single/batch), semantic search, and metadata filters.
"""

from pathlib import Path
from typing import Any

import chromadb
from chromadb.api.models.Collection import Collection

from src.shared.logger import get_logger

logger = get_logger(__name__)

DEFAULT_DB_PATH = Path("data/chroma_db")
COLLECTION_NAME = "sound-catalog"
EMBEDDING_MODEL = "paraphrase-multilingual-MiniLM-L12-v2"


class SoundCatalogDB:
    """ChromaDB-backed vector store for preset search."""

    def __init__(self, db_path: Path | str | None = None) -> None:
        self._db_path = Path(db_path) if db_path else DEFAULT_DB_PATH
        self._db_path.mkdir(parents=True, exist_ok=True)

        self._client = chromadb.PersistentClient(path=str(self._db_path))

        # Use sentence-transformers embedding function
        from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

        self._ef = SentenceTransformerEmbeddingFunction(
            model_name=EMBEDDING_MODEL,
        )

        self._collection: Collection = self._client.get_or_create_collection(
            name=COLLECTION_NAME,
            embedding_function=self._ef,  # type: ignore[arg-type]
            metadata={"hnsw:space": "cosine"},
        )
        logger.info(
            "SoundCatalogDB ready: %s (%d records)",
            self._db_path,
            self._collection.count(),
        )

    @property
    def collection(self) -> Collection:
        """Access the underlying ChromaDB collection."""
        return self._collection

    def count(self) -> int:
        """Number of records in the collection."""
        return self._collection.count()

    # ------------------------------------------------------------------
    # Upsert
    # ------------------------------------------------------------------

    def upsert(
        self,
        record_id: str,
        description: str,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Upsert a single record.

        Args:
            record_id: Unique ID (e.g. "Serum__Init Saw").
            description: Text for embedding (rich description).
            metadata: Filterable metadata (category, plugin, genre, etc.).
        """
        kwargs: dict[str, Any] = {
            "ids": [record_id],
            "documents": [description],
        }
        if metadata:
            kwargs["metadatas"] = [metadata]
        self._collection.upsert(**kwargs)

    def upsert_batch(
        self,
        ids: list[str],
        descriptions: list[str],
        metadatas: list[dict[str, Any]] | None = None,
    ) -> None:
        """Upsert a batch of records.

        Args:
            ids: List of unique IDs.
            descriptions: List of text descriptions for embedding.
            metadatas: Optional list of metadata dicts.
        """
        if not ids:
            return
        # Filter out empty metadata dicts (ChromaDB rejects them)
        metas = metadatas
        # ChromaDB handles batching internally, but we chunk at 500
        chunk_size = 500
        for i in range(0, len(ids), chunk_size):
            end = i + chunk_size
            kwargs: dict[str, Any] = {
                "ids": ids[i:end],
                "documents": descriptions[i:end],
            }
            if metas:
                kwargs["metadatas"] = metas[i:end]
            self._collection.upsert(**kwargs)

    # ------------------------------------------------------------------
    # Search
    # ------------------------------------------------------------------

    def search(
        self,
        query: str,
        n_results: int = 10,
        where: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Semantic search by text query.

        Args:
            query: Search text (EN or RU).
            n_results: Max results to return.
            where: ChromaDB metadata filter (e.g. {"category": "pad"}).

        Returns:
            List of dicts with keys: id, description, metadata, score.
            Score is cosine distance (lower = more similar).
        """
        kwargs: dict[str, Any] = {
            "query_texts": [query],
            "n_results": min(n_results, self.count()) if self.count() > 0 else n_results,
        }
        if where:
            kwargs["where"] = where

        results = self._collection.query(**kwargs)

        output: list[dict[str, Any]] = []
        if results and results["ids"] and results["ids"][0]:
            for idx, record_id in enumerate(results["ids"][0]):
                entry: dict[str, Any] = {
                    "id": record_id,
                    "description": results["documents"][0][idx] if results["documents"] else "",
                    "metadata": results["metadatas"][0][idx] if results["metadatas"] else {},
                    "score": results["distances"][0][idx] if results["distances"] else 0.0,
                }
                output.append(entry)

        return output

    # ------------------------------------------------------------------
    # Delete / Reset
    # ------------------------------------------------------------------

    def delete(self, record_id: str) -> None:
        """Delete a single record by ID."""
        self._collection.delete(ids=[record_id])

    def reset(self) -> None:
        """Delete and recreate the collection (for testing)."""
        self._client.delete_collection(COLLECTION_NAME)
        from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

        self._ef = SentenceTransformerEmbeddingFunction(
            model_name=EMBEDDING_MODEL,
        )
        self._collection = self._client.get_or_create_collection(
            name=COLLECTION_NAME,
            embedding_function=self._ef,  # type: ignore[arg-type]
            metadata={"hnsw:space": "cosine"},
        )
