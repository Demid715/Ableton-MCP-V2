"""Sound Catalog MCP Server — 18 tools for preset search, indexing, and analysis.

Tools:
  Scanning: scan_all_presets_deep
  Indexing: index_presets_to_catalog, index_stats
  Search:  search_sound, search_sound_by_character, search_similar,
           search_for_genre, get_plugin_affinity, get_best_plugin_for
  Analysis: analyze_sound_character, describe_sound_from_audio,
            match_sound_from_reference
  Description: generate_preset_description
  Catalog: catalog_count, catalog_get_preset
"""

from typing import Any

import numpy as np
from mcp.server.fastmcp import FastMCP

from src.shared.logger import get_logger
from src.sound_catalog.db import SoundCatalogDB

logger = get_logger(__name__)

mcp = FastMCP("Sound Catalog")

# Lazy singleton
_db: SoundCatalogDB | None = None


def _get_db() -> SoundCatalogDB:
    global _db
    if _db is None:
        _db = SoundCatalogDB()
    return _db


def _safe(fn: Any, *args: Any, **kwargs: Any) -> Any:
    """Wrap catalog operations with error handling."""
    try:
        return fn(*args, **kwargs)
    except Exception as e:
        logger.error("Sound Catalog tool error: %s", e)
        return {"error": str(e)}


# ===========================================================================
# Scanning
# ===========================================================================


@mcp.tool()
def scan_all_presets_deep() -> Any:
    """Scan ALL installed plugins and collect presets from 22+ parsers.

    Runs all parsers (Omnisphere, Serum, u-he, NKS/Arturia, FabFilter,
    kiloHearts, Eventide, native Ableton, etc.) + Plugin DB fallback.
    Returns count and summary. Does NOT index to ChromaDB — use
    index_presets_to_catalog() after scanning.
    """
    def _do() -> dict[str, Any]:
        from src.sound_catalog.indexer import _collect_all_presets

        records = _collect_all_presets()
        by_plugin: dict[str, int] = {}
        for r in records:
            by_plugin[r.plugin] = by_plugin.get(r.plugin, 0) + 1

        return {
            "total": len(records),
            "plugins": len(by_plugin),
            "top_plugins": dict(sorted(by_plugin.items(), key=lambda x: -x[1])[:20]),
        }

    return _safe(_do)


@mcp.tool()
def scan_omnisphere_library() -> Any:
    """Scan Omnisphere/Keyscape/Trilian preset library.

    Parses STEAM .db files for all Spectrasonics presets.
    Returns count and category breakdown.
    """
    def _do() -> dict[str, Any]:
        from src.sound_catalog.parsers.omnisphere import scan_omnisphere

        records = scan_omnisphere()
        by_cat: dict[str, int] = {}
        for r in records:
            by_cat[r.category or "uncategorized"] = by_cat.get(r.category or "uncategorized", 0) + 1
        return {
            "total": len(records),
            "plugin": "Omnisphere/Keyscape/Trilian",
            "by_category": dict(sorted(by_cat.items(), key=lambda x: -x[1])),
        }

    return _safe(_do)


@mcp.tool()
def scan_serum_presets() -> Any:
    """Scan Serum preset library (.fxp files).

    Returns count and category breakdown.
    """
    def _do() -> dict[str, Any]:
        from src.sound_catalog.parsers.serum import scan_serum

        records = scan_serum()
        by_cat: dict[str, int] = {}
        for r in records:
            by_cat[r.category or "uncategorized"] = by_cat.get(r.category or "uncategorized", 0) + 1
        return {
            "total": len(records),
            "plugin": "Serum",
            "by_category": dict(sorted(by_cat.items(), key=lambda x: -x[1])),
        }

    return _safe(_do)


@mcp.tool()
def scan_native_presets() -> Any:
    """Scan Ableton native instrument presets (.adv files).

    Returns count of native Ableton presets (Wavetable, Operator, etc.).
    """
    def _do() -> dict[str, Any]:
        from src.sound_catalog.parsers.ableton_native import scan_ableton_native

        records = scan_ableton_native()
        by_plugin: dict[str, int] = {}
        for r in records:
            by_plugin[r.plugin] = by_plugin.get(r.plugin, 0) + 1
        return {
            "total": len(records),
            "source": "Ableton Native",
            "by_plugin": dict(sorted(by_plugin.items(), key=lambda x: -x[1])),
        }

    return _safe(_do)


# ===========================================================================
# Indexing
# ===========================================================================


@mcp.tool()
def index_presets_to_catalog() -> Any:
    """Full pipeline: scan all presets → enrich with KB → upsert to ChromaDB.

    This is a heavy operation (~90 min for 66K+ presets on first run).
    Subsequent runs are incremental via upsert.
    Also builds plugin_affinity table in SQLite.
    """
    def _do() -> dict[str, Any]:
        from src.sound_catalog.indexer import index_presets_to_catalog as _index

        count = _index(db=_get_db())
        return {"status": "ok", "records_indexed": count}

    return _safe(_do)


@mcp.tool()
def index_stats() -> Any:
    """Get statistics about the indexed Sound Catalog.

    Returns total count, breakdown by plugin and by category.
    """
    def _do() -> dict[str, Any]:
        from src.sound_catalog.indexer import index_stats as _stats

        return _stats(db=_get_db())

    return _safe(_do)


# ===========================================================================
# Search
# ===========================================================================


@mcp.tool()
def search_sound(
    query: str,
    category: str = "",
    plugin: str = "",
    genre: str = "",
    n_results: int = 10,
) -> Any:
    """Semantic search across ALL 66K+ presets in Sound Catalog.

    Supports English and Russian queries. Uses ChromaDB vector search
    with plugin affinity boost.

    Args:
        query: Natural language query (e.g. "warm analog bass", "яркий лид").
        category: Optional filter (bass, pad, lead, keys, drums, fx, arp).
        plugin: Optional plugin filter.
        genre: Optional genre hint for affinity boost.
        n_results: Number of results (default 10).
    """
    def _do() -> list[dict[str, Any]]:
        from src.sound_catalog.search import search_sound as _search

        return _search(
            query,
            db=_get_db(),
            category=category or None,
            plugin=plugin or None,
            genre=genre or None,
            n_results=n_results,
        )

    return _safe(_do)


@mcp.tool()
def search_sound_by_character(
    characters: list[str],
    category: str = "",
    n_results: int = 10,
) -> Any:
    """Search presets by character tags (e.g. ['warm', 'bright', 'aggressive']).

    Args:
        characters: List of character descriptors.
        category: Optional category filter.
        n_results: Number of results.
    """
    def _do() -> list[dict[str, Any]]:
        from src.sound_catalog.search import search_sound_by_character as _search

        return _search(
            characters,
            db=_get_db(),
            category=category or None,
            n_results=n_results,
        )

    return _safe(_do)


@mcp.tool()
def search_similar(
    preset_id: str,
    n_results: int = 5,
) -> Any:
    """Find presets similar to a given preset by its ID.

    Args:
        preset_id: Preset ID (e.g. "serum__fat_bass").
        n_results: Number of similar presets to return.
    """
    def _do() -> list[dict[str, Any]]:
        from src.sound_catalog.search import search_similar as _search

        return _search(
            preset_id,
            db=_get_db(),
            n_results=n_results,
        )

    return _safe(_do)


@mcp.tool()
def search_for_genre(
    genre: str,
    role: str = "",
    n_results: int = 10,
) -> Any:
    """Search presets optimized for a specific genre.

    Uses genre-specific query templates (dark_rnb, trap, drill, etc.).

    Args:
        genre: Genre name (dark_rnb, trap, pop, drill, neo_soul, house, etc.).
        role: Optional role/category (bass, pad, lead, drums).
        n_results: Number of results.
    """
    def _do() -> list[dict[str, Any]]:
        from src.sound_catalog.search import search_for_genre as _search

        return _search(
            genre,
            role=role or "",
            db=_get_db(),
            n_results=n_results,
        )

    return _safe(_do)


@mcp.tool()
def get_plugin_affinity(
    category: str,
    top_n: int = 10,
) -> Any:
    """Get ranked plugins for a category based on affinity scores.

    Args:
        category: Sound category (bass, pad, lead, keys, drums, fx).
        top_n: Number of top plugins to return.
    """
    def _do() -> list[dict[str, Any]]:
        from src.sound_catalog.search import get_plugin_affinity as _affinity

        return _affinity(category, top_n=top_n)

    return _safe(_do)


@mcp.tool()
def get_best_plugin_for(
    description: str,
    n_results: int = 5,
) -> Any:
    """Find the best plugins for a given sound description.

    Aggregates search results by plugin, returns ranked list.

    Args:
        description: Sound description (e.g. "warm analog pad with slow attack").
        n_results: Number of top plugins to return.
    """
    def _do() -> list[dict[str, Any]]:
        from src.sound_catalog.search import get_best_plugin_for as _best

        return _best(description, db=_get_db(), n_results=n_results)

    return _safe(_do)


# ===========================================================================
# Audio Analysis & Reference Matching
# ===========================================================================


@mcp.tool()
def analyze_sound_character(
    audio_json: dict[str, Any],
    sr: int = 44100,
) -> Any:
    """Analyze audio buffer and extract sound characteristics.

    Returns brightness, warmth, attack_speed, energy, spectral_centroid,
    harmonic_richness — all as 0.0-1.0 values.

    Args:
        audio_json: Dict with "samples" key (list of float).
        sr: Sample rate.
    """
    def _do() -> dict[str, float]:
        from src.sound_catalog.reference_matcher import (
            analyze_sound_character as _analyze,
        )

        samples = audio_json.get("samples", [])
        audio = np.array(samples, dtype=np.float64)
        return _analyze(audio, sr)

    return _safe(_do)


@mcp.tool()
def describe_sound_from_audio(
    character: dict[str, float],
) -> Any:
    """Convert sound characteristics to text description for search.

    Rule-based, no API calls. Maps numeric values to descriptive keywords.

    Args:
        character: Dict from analyze_sound_character (brightness, warmth, etc.).
    """
    def _do() -> str:
        from src.sound_catalog.reference_matcher import (
            describe_sound_from_audio as _describe,
        )

        return _describe(character)

    return _safe(_do)


@mcp.tool()
def match_sound_from_reference(
    audio_json: dict[str, Any],
    sr: int = 44100,
    n_results: int = 5,
    category: str = "",
) -> Any:
    """Full pipeline: analyze audio → describe → search matching presets.

    Captures audio characteristics, generates text description,
    and finds the closest presets in the Sound Catalog.

    Args:
        audio_json: Dict with "samples" key (list of float).
        sr: Sample rate.
        n_results: Number of preset matches.
        category: Optional category override.
    """
    def _do() -> dict[str, Any]:
        from src.sound_catalog.reference_matcher import (
            match_sound_from_reference as _match,
        )

        samples = audio_json.get("samples", [])
        audio = np.array(samples, dtype=np.float64)
        return _match(
            audio,
            sr=sr,
            db=_get_db(),
            n_results=n_results,
            category=category or None,
        )

    return _safe(_do)


# ===========================================================================
# Description Generator
# ===========================================================================


@mcp.tool()
def generate_preset_description(
    name: str,
    plugin: str = "",
    category: str = "",
    subcategory: str = "",
    tags: list[str] | None = None,
    library: str = "",
) -> Any:
    """Generate a rich text description for a preset.

    Rule-based, bilingual (EN + RU). Combines name analysis,
    category descriptors, plugin hints, and tags.

    Args:
        name: Preset name.
        plugin: Plugin name.
        category: Category (bass, pad, lead, etc.).
        subcategory: Subcategory.
        tags: Extra tags.
        library: Library name.
    """
    def _do() -> str:
        from src.sound_catalog.description_gen import generate_description

        return generate_description(
            name=name,
            plugin=plugin,
            category=category,
            subcategory=subcategory,
            tags=tags,
            library=library,
        )

    return _safe(_do)


# ===========================================================================
# Catalog Utilities
# ===========================================================================


@mcp.tool()
def catalog_count() -> Any:
    """Get the total number of presets in the Sound Catalog ChromaDB."""
    def _do() -> dict[str, int]:
        return {"count": _get_db().count()}

    return _safe(_do)


@mcp.tool()
def catalog_get_preset(preset_id: str) -> Any:
    """Get a specific preset by ID from the Sound Catalog.

    Args:
        preset_id: Preset ID (e.g. "serum__fat_bass").
    """
    def _do() -> dict[str, Any]:
        result = _get_db().collection.get(
            ids=[preset_id],
            include=["metadatas", "documents"],
        )
        if not result or not result["ids"]:
            return {"error": f"Preset '{preset_id}' not found"}
        return {
            "id": result["ids"][0],
            "description": result["documents"][0] if result["documents"] else "",
            "metadata": result["metadatas"][0] if result["metadatas"] else {},
        }

    return _safe(_do)


if __name__ == "__main__":
    mcp.run(transport="stdio")
