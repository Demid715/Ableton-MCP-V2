"""Preset Indexer — orchestrates all parsers → batch upsert to ChromaDB.

Scans all preset sources, enriches descriptions with KB plugin data,
and uploads to ChromaDB in batches. Also builds plugin_affinity table in SQLite.
"""

import sqlite3
from collections.abc import Callable
from pathlib import Path
from typing import Any

from src.shared.logger import get_logger
from src.sound_catalog.db import SoundCatalogDB
from src.sound_catalog.preset_record import PresetRecord

logger = get_logger(__name__)

DEFAULT_PLUGIN_DB = Path("data/plugin_db.sqlite")
BATCH_SIZE = 500


def _collect_all_presets() -> list[PresetRecord]:
    """Run all parsers and collect presets."""
    all_records: list[PresetRecord] = []

    # Import all parsers
    from src.sound_catalog.parsers.ableton_native import scan_ableton_native
    from src.sound_catalog.parsers.eventide import scan_eventide
    from src.sound_catalog.parsers.fabfilter import scan_fabfilter
    from src.sound_catalog.parsers.generic import scan_fxp, scan_vstpreset
    from src.sound_catalog.parsers.kilohearts import scan_kilohearts
    from src.sound_catalog.parsers.nks import scan_nks
    from src.sound_catalog.parsers.omnisphere import scan_omnisphere
    from src.sound_catalog.parsers.remaining import (
        scan_alchemy,
        scan_ana2,
        scan_bias,
        scan_curve2,
        scan_guitar_rig,
        scan_labs,
        scan_softube,
        scan_soundtoys,
        scan_sublab,
        scan_valhalla,
        scan_xo,
    )
    from src.sound_catalog.parsers.serum import scan_serum
    from src.sound_catalog.parsers.uhe import scan_uhe
    from src.sound_catalog.parsers.xml_presets import (
        scan_izotope,
        scan_melda,
        scan_oeksound,
        scan_output,
    )

    scanners: list[tuple[str, Callable[[], list[PresetRecord]]]] = [
        ("NKS", scan_nks),
        ("Omnisphere", scan_omnisphere),
        ("Serum", scan_serum),
        ("Guitar Rig", scan_guitar_rig),
        ("u-he", scan_uhe),
        ("FabFilter", scan_fabfilter),
        ("Eventide", scan_eventide),
        ("Soundtoys", scan_soundtoys),
        ("Output", scan_output),
        ("Melda", scan_melda),
        ("Valhalla", scan_valhalla),
        ("iZotope", scan_izotope),
        ("oeksound", scan_oeksound),
        ("kiloHearts", scan_kilohearts),
        ("ANA 2", scan_ana2),
        ("Curve 2", scan_curve2),
        ("BIAS", scan_bias),
        ("LABS", scan_labs),
        ("Softube", scan_softube),
        ("SubLab", scan_sublab),
        ("XO", scan_xo),
        ("Alchemy", scan_alchemy),
        ("Ableton Native", scan_ableton_native),
        ("Generic FXP", scan_fxp),
        ("Generic VST3", scan_vstpreset),
    ]

    for name, scanner in scanners:
        try:
            records = scanner()
            all_records.extend(records)
            logger.info("Scanner %s: %d records", name, len(records))
        except Exception as e:
            logger.warning("Scanner %s failed: %s", name, e)

    # Plugin DB fallback — exclude plugins already covered
    covered_plugins = {r.plugin for r in all_records}
    try:
        from src.sound_catalog.parsers.plugin_db_fallback import scan_plugin_db

        fallback = scan_plugin_db(exclude_plugins=covered_plugins)
        all_records.extend(fallback)
        logger.info("Plugin DB fallback: %d records", len(fallback))
    except Exception as e:
        logger.warning("Plugin DB fallback failed: %s", e)

    # Deduplicate by id
    seen: dict[str, PresetRecord] = {}
    for r in all_records:
        seen[r.id] = r  # last wins (shouldn't matter much)
    deduped = list(seen.values())

    logger.info(
        "Collected %d presets (%d unique) from %d scanners",
        len(all_records),
        len(deduped),
        len(scanners) + 1,
    )
    return deduped


def _load_kb_enrichment() -> dict[str, dict[str, Any]]:
    """Load plugin KB data for description enrichment.

    Returns:
        Dict mapping lowercase plugin name → KB data dict with
        sound_character, best_use, genre_tricks keys.
    """
    try:
        from src.plugin_intelligence.kb_reader import KnowledgeBaseReader

        kb = KnowledgeBaseReader()
        enrichment: dict[str, dict[str, Any]] = {}
        for name in kb.list_all_plugins():
            info = kb.get_plugin_info(name)
            if info:
                enrichment[name.lower()] = info
        logger.info("Loaded KB enrichment for %d plugins", len(enrichment))
        return enrichment
    except Exception as e:
        logger.warning("Failed to load KB enrichment: %s", e)
        return {}


def _enrich_description(record: PresetRecord, kb_data: dict[str, dict[str, Any]]) -> str:
    """Enrich preset description with KB plugin data."""
    desc = record.description

    # Find KB entry for this plugin (fuzzy: try exact, then partial)
    plugin_lower = record.plugin.lower()
    kb_info = kb_data.get(plugin_lower)
    if not kb_info:
        # Try partial match
        for kb_name, info in kb_data.items():
            if plugin_lower in kb_name or kb_name in plugin_lower:
                kb_info = info
                break

    if not kb_info:
        return desc

    # Add sound character keywords
    character = kb_info.get("sound_character", "")
    if character and character not in desc:
        desc = f"{desc}, {character}"

    # Add best use info
    best_use = kb_info.get("best_use", "")
    if best_use and len(desc) < 300:
        desc = f"{desc}, {best_use}"

    return desc


def _build_plugin_affinity(
    records: list[PresetRecord],
    kb_data: dict[str, dict[str, Any]],
    db_path: Path | None = None,
) -> None:
    """Build plugin_affinity table in SQLite from preset stats + KB data."""
    if db_path is None:
        db_path = DEFAULT_PLUGIN_DB
    if not db_path.exists():
        logger.warning("Plugin DB not found at %s, skipping affinity", db_path)
        return

    # Count presets per plugin per category
    stats: dict[str, dict[str, int]] = {}
    for r in records:
        if r.plugin not in stats:
            stats[r.plugin] = {}
        cat = r.category or "other"
        stats[r.plugin][cat] = stats[r.plugin].get(cat, 0) + 1

    conn = sqlite3.connect(str(db_path))
    conn.execute(
        "CREATE TABLE IF NOT EXISTS plugin_affinity ("
        "plugin_name TEXT, category TEXT, strength REAL, "
        "genres TEXT, PRIMARY KEY (plugin_name, category))"
    )
    conn.execute("DELETE FROM plugin_affinity")

    rows: list[tuple[str, str, float, str]] = []
    for plugin, cats in stats.items():
        total = sum(cats.values())
        if total == 0:
            continue

        # Get genres from KB
        plugin_lower = plugin.lower()
        kb_info = kb_data.get(plugin_lower, {})
        genre_tricks = kb_info.get("genre_tricks", {})
        genres = ",".join(genre_tricks.keys()) if genre_tricks else ""

        for cat, count in cats.items():
            strength = count / total
            rows.append((plugin, cat, strength, genres))

    conn.executemany(
        "INSERT OR REPLACE INTO plugin_affinity VALUES (?, ?, ?, ?)",
        rows,
    )
    conn.commit()
    conn.close()
    logger.info("Built plugin_affinity: %d entries", len(rows))


def index_presets_to_catalog(
    db: SoundCatalogDB | None = None,
    plugin_db_path: Path | None = None,
) -> int:
    """Main entry point: scan all → enrich → upsert to ChromaDB.

    Args:
        db: Optional SoundCatalogDB instance (creates one if None).
        plugin_db_path: Path to plugin_db.sqlite for affinity table.

    Returns:
        Number of records indexed.
    """
    if db is None:
        db = SoundCatalogDB()

    # 1. Collect all presets
    records = _collect_all_presets()
    if not records:
        logger.warning("No presets found to index")
        return 0

    # 2. Load KB for enrichment
    kb_data = _load_kb_enrichment()

    # 3. Build plugin affinity table
    _build_plugin_affinity(records, kb_data, plugin_db_path)

    # 4. Enrich descriptions and prepare batch
    ids: list[str] = []
    descriptions: list[str] = []
    metadatas: list[dict[str, str]] = []

    for r in records:
        enriched_desc = _enrich_description(r, kb_data)
        ids.append(r.id)
        descriptions.append(enriched_desc)
        metadatas.append(r.to_metadata())

    # 5. Batch upsert
    logger.info("Upserting %d records to ChromaDB...", len(ids))
    db.upsert_batch(ids, descriptions, metadatas)

    final_count = db.count()
    logger.info("Indexing complete: %d records in ChromaDB", final_count)
    return final_count


def index_stats(db: SoundCatalogDB | None = None) -> dict[str, Any]:
    """Get statistics about the indexed catalog.

    Returns:
        Dict with total, by_plugin, by_category counts.
    """
    if db is None:
        db = SoundCatalogDB()

    total = db.count()
    if total == 0:
        return {"total": 0, "by_plugin": {}, "by_category": {}}

    # Sample records to get stats (ChromaDB doesn't support GROUP BY)
    # We query without text to get all metadata
    results = db.collection.get(
        limit=min(total, 50000),
        include=["metadatas"],
    )

    by_plugin: dict[str, int] = {}
    by_category: dict[str, int] = {}

    if results and results["metadatas"]:
        for meta in results["metadatas"]:
            plugin = str(meta.get("plugin", "unknown")) if meta else "unknown"
            category = str(meta.get("category", "unknown")) if meta else "unknown"
            by_plugin[plugin] = by_plugin.get(plugin, 0) + 1
            by_category[category] = by_category.get(category, 0) + 1

    return {
        "total": total,
        "by_plugin": dict(sorted(by_plugin.items(), key=lambda x: -x[1])),
        "by_category": dict(sorted(by_category.items(), key=lambda x: -x[1])),
    }
