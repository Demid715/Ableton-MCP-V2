"""Eventide .tide (JSON) preset parser.

Eventide stores presets as .tide JSON files in Documents/Eventide/<Plugin>/Presets/.
Each .tide file is a JSON dict with parameter values.
Preset name = filename, category = plugin type.
"""

import os
import re
from pathlib import Path

from src.shared.logger import get_logger
from src.sound_catalog.preset_record import PresetRecord

logger = get_logger(__name__)

EVENTIDE_SEARCH_PATHS = [
    Path.home() / "Documents" / "Eventide",
]

# Eventide plugin -> category
EVENTIDE_PLUGIN_CATEGORY: dict[str, str] = {
    "2016 StereoRoom": "reverb",
    "Blackhole": "reverb",
    "CrushStation": "distortion",
    "Crystals": "fx",
    "EChannel": "channel",
    "EQ45": "eq",
    "EQ65": "eq",
    "H3000 Band Delays": "delay",
    "H3000 Factory": "fx",
    "H910 Harmonizer": "pitch",
    "H949 Harmonizer": "pitch",
    "Instant Flanger Mk II": "modulation",
    "Instant Phaser Mk II": "modulation",
    "MangledVerb": "reverb",
    "MicroPitch": "pitch",
    "Octavox": "pitch",
    "Omnipressor": "compressor",
    "Physion": "fx",
    "Quadravox": "pitch",
    "Rotary Mod": "modulation",
    "SP2016 Reverb": "reverb",
    "ShimmerVerb": "reverb",
    "SplitEQ": "eq",
    "Spring": "reverb",
    "TriceraChorus": "modulation",
    "Tverb": "reverb",
    "UltraChannel": "channel",
    "UltraReverb": "reverb",
    "UltraTap": "delay",
    "Undulator": "modulation",
}


def _make_id(plugin: str, name: str) -> str:
    plugin_clean = re.sub(r"[^\w]", "", plugin.lower())
    name_clean = re.sub(r"[^\w\s-]", "", name.lower())
    name_clean = re.sub(r"\s+", "_", name_clean.strip())
    return f"eventide_{plugin_clean}__{name_clean}"


def scan_eventide(
    search_paths: list[Path] | None = None,
) -> list[PresetRecord]:
    """Scan Eventide .tide presets.

    Args:
        search_paths: Override search paths.

    Returns:
        List of PresetRecords.
    """
    paths = search_paths or EVENTIDE_SEARCH_PATHS
    records: list[PresetRecord] = []

    for base in paths:
        if not base.exists():
            continue

        for plugin_dir in sorted(base.iterdir()):
            if not plugin_dir.is_dir():
                continue

            plugin_name = plugin_dir.name
            category = EVENTIDE_PLUGIN_CATEGORY.get(plugin_name, "effect")

            for root, _dirs, files in os.walk(str(plugin_dir)):
                for fn in sorted(files):
                    if not fn.lower().endswith(".tide"):
                        continue

                    name = fn[:-5]
                    filepath = os.path.join(root, fn)

                    # Subcategory from folder
                    rel = Path(root).relative_to(plugin_dir)
                    subcategory = str(rel) if str(rel) != "." else ""
                    # Clean up "Presets" prefix
                    if subcategory.startswith("Presets"):
                        subcategory = subcategory[8:] if len(subcategory) > 8 else ""

                    desc = f"{name}, {plugin_name}, Eventide, {category}"

                    records.append(PresetRecord(
                        id=_make_id(plugin_name, name),
                        name=name,
                        plugin=plugin_name,
                        category=category,
                        subcategory=subcategory,
                        library="Eventide",
                        description=desc,
                        source_path=filepath,
                    ))

    logger.info("Scanned %d Eventide presets", len(records))
    return records
