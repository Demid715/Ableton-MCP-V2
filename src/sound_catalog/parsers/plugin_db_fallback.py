"""Fallback parser: creates catalog entries from plugin_db.sqlite.

For plugins that don't have scannable preset files (Soundtoys, Softube,
Valhalla, PSP, etc.), we create minimal entries so the AI knows they exist
and what they're good for.
"""

import re
import sqlite3
from pathlib import Path

from src.shared.logger import get_logger
from src.sound_catalog.preset_record import PresetRecord

logger = get_logger(__name__)

PLUGIN_DB_PATH = Path("data/plugin_db.sqlite")

# Subcategory -> standard category for effects
EFFECT_CATEGORY_MAP: dict[str, str] = {
    "eq": "eq",
    "compressor": "compressor",
    "limiter": "limiter",
    "reverb": "reverb",
    "delay": "delay",
    "saturation": "saturation",
    "distortion": "distortion",
    "modulation": "modulation",
    "filter": "filter",
    "gate": "gate",
    "deesser": "deesser",
    "pitch": "pitch",
    "dynamics": "compressor",
    "stereo": "stereo",
    "channel": "channel",
    "mastering": "mastering",
    "guitar-amp": "amp",
    "drums": "drums",
    "vocal": "vocal",
    "metering": "utility",
    "utility": "utility",
}

# Instrument subcategory -> standard
INSTRUMENT_CATEGORY_MAP: dict[str, str] = {
    "synth": "lead",
    "keys": "keys",
    "bass": "bass",
    "drums": "drums",
    "sampler": "keys",
}


def _make_id(name: str) -> str:
    clean = re.sub(r"[^\w\s-]", "", name.lower())
    clean = re.sub(r"\s+", "_", clean.strip())
    return f"plugin__{clean}"


def scan_plugin_db(
    db_path: Path | None = None,
    exclude_plugins: set[str] | None = None,
) -> list[PresetRecord]:
    """Create fallback catalog entries from plugin_db.sqlite.

    Creates one entry per unique plugin (deduplicating VST2/VST3 variants).

    Args:
        db_path: Override database path.
        exclude_plugins: Plugin names already covered by other scanners.

    Returns:
        List of PresetRecords (one per plugin).
    """
    path = db_path or PLUGIN_DB_PATH
    if not path.exists():
        logger.warning("Plugin DB not found: %s", path)
        return []

    excluded = exclude_plugins or set()

    conn = sqlite3.connect(str(path))
    rows = conn.execute(
        "SELECT DISTINCT name, vendor, category, subcategory FROM plugins ORDER BY name"
    ).fetchall()
    conn.close()

    records: list[PresetRecord] = []
    seen: set[str] = set()

    for name, vendor, cat, subcat in rows:
        # Skip if already covered by another scanner
        if name in excluded:
            continue

        rid = _make_id(name)
        if rid in seen:
            continue
        seen.add(rid)

        # Determine category
        category = ""
        if subcat:
            subcat_lower = subcat.lower().split("/")[-1] if "/" in subcat else subcat.lower()
            if cat and "instrument" in cat.lower():
                category = INSTRUMENT_CATEGORY_MAP.get(subcat_lower, subcat_lower)
            else:
                category = EFFECT_CATEGORY_MAP.get(subcat_lower, subcat_lower)

        vendor_str = vendor or "Unknown"
        subcat_str = subcat or ""
        desc = f"{name}, {vendor_str}"
        if category:
            desc += f", {category}"
        if subcat_str and subcat_str.lower() != category:
            desc += f", {subcat_str}"
        cat_label = cat or ""
        if cat_label and "instrument" in cat_label.lower():
            desc += ", instrument, synthesizer"
        elif cat_label and "effect" in cat_label.lower():
            desc += ", effect, audio processing"

        records.append(PresetRecord(
            id=rid,
            name=name,
            plugin=name,
            category=category,
            library=vendor_str,
            description=desc,
            source_path="plugin_db",
        ))

    logger.info("Created %d fallback entries from plugin DB", len(records))
    return records
