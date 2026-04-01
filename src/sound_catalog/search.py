"""Semantic Search Engine for Sound Catalog.

Provides high-level search functions over ChromaDB with plugin affinity
boost from SQLite plugin_affinity table. Supports English and Russian queries,
metadata filters, similar-preset lookup, and genre-aware search.

All functions search across ALL 79.5K+ presets from all installed plugins.
"""

import sqlite3
from pathlib import Path
from typing import Any

from src.shared.logger import get_logger
from src.sound_catalog.db import SoundCatalogDB

logger = get_logger(__name__)

DEFAULT_PLUGIN_DB = Path("data/plugin_db.sqlite")

# Affinity boost: multiply semantic score by (1 + boost) for matching plugins
AFFINITY_BOOST = 0.10


def _load_plugin_affinity(
    category: str,
    db_path: Path | None = None,
) -> dict[str, float]:
    """Load plugin affinity scores for a category from SQLite.

    Returns:
        Dict mapping plugin_name → strength score (0.0-1.0).
    """
    path = db_path or DEFAULT_PLUGIN_DB
    if not path.exists():
        return {}

    try:
        conn = sqlite3.connect(str(path))
        rows = conn.execute(
            "SELECT plugin_name, strength FROM plugin_affinity WHERE category = ?",
            (category,),
        ).fetchall()
        conn.close()
        return {name: strength for name, strength in rows}
    except Exception:
        return {}


def _load_genres_for_plugin(
    plugin_name: str,
    db_path: Path | None = None,
) -> list[str]:
    """Get genre associations for a plugin from affinity table."""
    path = db_path or DEFAULT_PLUGIN_DB
    if not path.exists():
        return []

    try:
        conn = sqlite3.connect(str(path))
        row = conn.execute(
            "SELECT genres FROM plugin_affinity WHERE plugin_name = ? LIMIT 1",
            (plugin_name,),
        ).fetchone()
        conn.close()
        if row and row[0]:
            return [g.strip() for g in row[0].split(",") if g.strip()]
        return []
    except Exception:
        return []


def _apply_affinity_boost(
    results: list[dict[str, Any]],
    category: str | None = None,
    db_path: Path | None = None,
) -> list[dict[str, Any]]:
    """Re-rank results with plugin affinity boost.

    ChromaDB returns cosine distance (lower = better). We convert to
    similarity (1 - distance), apply affinity boost, then sort descending.
    """
    if not category or not results:
        return results

    affinity = _load_plugin_affinity(category, db_path)
    if not affinity:
        return results

    for r in results:
        plugin = r.get("metadata", {}).get("plugin", "")
        strength = affinity.get(plugin, 0.0)
        # Convert distance to similarity, apply boost, store as score
        similarity = 1.0 - r.get("score", 0.0)
        boosted = similarity * (1.0 + strength * AFFINITY_BOOST)
        r["similarity"] = boosted
        r["affinity_boost"] = strength

    results.sort(key=lambda x: x.get("similarity", 0.0), reverse=True)
    return results


# ------------------------------------------------------------------
# Public API
# ------------------------------------------------------------------


def search_sound(
    query: str,
    db: SoundCatalogDB | None = None,
    category: str | None = None,
    plugin: str | None = None,
    genre: str | None = None,
    n_results: int = 10,
    plugin_db_path: Path | None = None,
) -> list[dict[str, Any]]:
    """Semantic search across ALL presets in Sound Catalog.

    Searches all 79.5K+ presets from all installed plugins.
    Supports English and Russian queries via multilingual embeddings.

    Args:
        query: Natural language description (EN/RU).
        db: SoundCatalogDB instance (creates default if None).
        category: Filter by category (pad, bass, lead, etc.).
        plugin: Filter by plugin name.
        genre: Append genre context to query for better results.
        n_results: Max results to return.
        plugin_db_path: Override SQLite path for affinity.

    Returns:
        List of dicts: id, name, plugin, category, description,
        score (distance), similarity, affinity_boost.
    """
    if db is None:
        db = SoundCatalogDB()

    # Build enriched query
    search_query = query
    if genre:
        search_query = f"{query}, {genre} style"

    # Build metadata filter
    # ChromaDB only supports exact match on strings, so for plugin names
    # that are prefixes (e.g. "FabFilter" → "FabFilter Pro-Q 3"), we do
    # a broader search and post-filter. Exact names still use the fast path.
    where: dict[str, Any] | None = None
    plugin_postfilter: str | None = None
    filters: list[dict[str, str]] = []
    if category:
        filters.append({"category": category})
    if plugin:
        filters.append({"plugin": plugin})

    if len(filters) == 1:
        where = filters[0]
    elif len(filters) > 1:
        where = {"$and": filters}

    # Query ChromaDB
    raw = db.search(search_query, n_results=n_results, where=where)

    # If exact plugin filter returned nothing, retry with post-filter (prefix match)
    if plugin and not raw:
        # Remove plugin AND category from ChromaDB filter — search broadly,
        # then post-filter by plugin prefix. We need a large pool because
        # the target plugin may be rare (e.g. FabFilter has ~20 presets in 67K).
        fetch_pool = max(n_results * 20, 200)
        raw = db.search(search_query, n_results=fetch_pool, where=None)
        plugin_postfilter = plugin.lower()

    # Normalize output
    results = _normalize_results(raw)

    # Post-filter by plugin prefix if needed
    if plugin_postfilter:
        results = [
            r for r in results
            if plugin_postfilter in r.get("plugin", "").lower()
        ][:n_results]

    # Apply affinity boost
    results = _apply_affinity_boost(results, category, plugin_db_path)

    return results


def search_sound_by_character(
    characters: list[str],
    db: SoundCatalogDB | None = None,
    category: str | None = None,
    n_results: int = 10,
) -> list[dict[str, Any]]:
    """Search by sound character tags (dark, warm, aggressive, etc.).

    Args:
        characters: List of character descriptors.
        category: Optional category filter.
        n_results: Max results.

    Returns:
        Search results ranked by semantic match.
    """
    query = ", ".join(characters)
    return search_sound(query, db=db, category=category, n_results=n_results)


def search_similar(
    preset_id: str,
    db: SoundCatalogDB | None = None,
    n_results: int = 5,
) -> list[dict[str, Any]]:
    """Find presets similar to a given preset.

    Retrieves the preset's description and uses it as a search query,
    excluding the original preset from results.

    Args:
        preset_id: ID of the reference preset.
        n_results: Max similar results.

    Returns:
        Similar presets (excluding the original).
    """
    if db is None:
        db = SoundCatalogDB()

    # Get the reference preset
    try:
        ref = db.collection.get(ids=[preset_id], include=["documents", "metadatas"])
    except Exception:
        return []

    if not ref or not ref["documents"] or not ref["documents"][0]:
        return []

    description = ref["documents"][0]
    # Search with the description
    raw = db.search(description, n_results=n_results + 1)

    # Exclude the original
    results = _normalize_results(raw)
    results = [r for r in results if r["id"] != preset_id]

    return results[:n_results]


def search_for_genre(
    genre: str,
    role: str,
    db: SoundCatalogDB | None = None,
    n_results: int = 10,
    plugin_db_path: Path | None = None,
) -> list[dict[str, Any]]:
    """Find best presets for a genre + role combination.

    Builds a genre-aware query and applies affinity boost.

    Args:
        genre: Genre name (dark_rnb, trap, pop, drill, neo_soul, etc.).
        role: Sound role (pad, bass, lead, keys, drums, fx, etc.).
        n_results: Max results.

    Returns:
        Genre-optimized search results.
    """
    # Genre-specific query enrichment
    genre_descriptors = GENRE_QUERY_MAP.get(genre, genre)
    query = f"{role} {genre_descriptors}"

    return search_sound(
        query,
        db=db,
        category=role,
        n_results=n_results,
        plugin_db_path=plugin_db_path,
    )


def get_plugin_affinity(
    category: str,
    db_path: Path | None = None,
    top_n: int = 10,
) -> list[dict[str, Any]]:
    """Get plugin ranking for a sound category.

    Returns ALL plugins with affinity for the category, not just one.

    Args:
        category: Sound category (pad, bass, lead, etc.).
        top_n: Max plugins to return.

    Returns:
        List of dicts: plugin_name, strength, genres.
    """
    affinity = _load_plugin_affinity(category, db_path)
    if not affinity:
        return []

    ranked = sorted(affinity.items(), key=lambda x: -x[1])[:top_n]

    results: list[dict[str, Any]] = []
    for plugin_name, strength in ranked:
        genres = _load_genres_for_plugin(plugin_name, db_path)
        results.append({
            "plugin_name": plugin_name,
            "strength": round(strength, 3),
            "genres": genres,
        })

    return results


def get_best_plugin_for(
    description: str,
    db: SoundCatalogDB | None = None,
    n_results: int = 5,
) -> list[dict[str, Any]]:
    """Find best plugins for a sound description.

    Searches all presets, then aggregates by plugin to find which
    plugins have the most relevant presets.

    Args:
        description: Natural language sound description.
        n_results: Max plugins to return.

    Returns:
        List of dicts: plugin, best_preset, avg_similarity, count.
    """
    if db is None:
        db = SoundCatalogDB()

    # Search with more results to get good plugin coverage
    raw = db.search(description, n_results=min(50, db.count()))
    results = _normalize_results(raw)

    # Aggregate by plugin
    plugin_scores: dict[str, list[dict[str, Any]]] = {}
    for r in results:
        plugin = r.get("plugin", "unknown")
        if plugin not in plugin_scores:
            plugin_scores[plugin] = []
        plugin_scores[plugin].append(r)

    # Rank plugins by average similarity of their top presets
    ranked: list[dict[str, Any]] = []
    for plugin, presets in plugin_scores.items():
        similarities = [1.0 - p.get("score", 0.0) for p in presets[:5]]
        avg_sim = sum(similarities) / len(similarities) if similarities else 0.0
        ranked.append({
            "plugin": plugin,
            "best_preset": presets[0]["name"] if presets else "",
            "best_preset_id": presets[0]["id"] if presets else "",
            "avg_similarity": round(avg_sim, 4),
            "preset_count": len(presets),
        })

    ranked.sort(key=lambda x: x["avg_similarity"], reverse=True)
    return ranked[:n_results]


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------


def _normalize_results(raw: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Normalize raw ChromaDB results to a consistent format."""
    results: list[dict[str, Any]] = []
    for r in raw:
        meta = r.get("metadata", {})
        entry: dict[str, Any] = {
            "id": r.get("id", ""),
            "name": meta.get("name", ""),
            "plugin": meta.get("plugin", ""),
            "category": meta.get("category", ""),
            "subcategory": meta.get("subcategory", ""),
            "library": meta.get("library", ""),
            "description": r.get("description", ""),
            "score": r.get("score", 0.0),
            "similarity": 1.0 - r.get("score", 0.0),
        }
        results.append(entry)
    return results


# Genre query enrichment
GENRE_QUERY_MAP: dict[str, str] = {
    "dark_rnb": "dark atmospheric moody R&B The Weeknd style",
    "trap": "aggressive hard-hitting 808 trap hip-hop",
    "drill": "dark sliding 808 UK drill aggressive",
    "neo_soul": "warm vintage soulful rhodes organic neo-soul",
    "pop": "bright clean polished modern pop",
    "rnb_modern": "smooth bouncy modern R&B minimal",
    "lofi_hiphop": "dusty vinyl warm lo-fi chill hip-hop",
    "house": "groovy four-on-floor deep house electronic",
    "afrobeats": "polyrhythmic bouncy log drum afrobeats",
    "reggaeton": "dembow rhythm latin reggaeton bouncy",
}
