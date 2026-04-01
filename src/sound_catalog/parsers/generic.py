"""Generic preset scanners for VST2 (.fxp/.fxb) and VST3 (.vstpreset).

Extracts preset name from filename, category from parent folder structure.
"""

import os
import re
from pathlib import Path

from src.shared.logger import get_logger
from src.sound_catalog.preset_record import PresetRecord

logger = get_logger(__name__)

# Common VST2 preset locations
FXP_SEARCH_PATHS = [
    Path(r"C:\Program Files\VSTPlugins"),
    Path(r"C:\Program Files\Steinberg\VSTPlugins"),
    Path.home() / "Documents" / "VST Presets",
]

# VST3 preset location (standard)
VST3_PRESET_PATH = Path.home() / "Documents" / "VST3 Presets"


def _make_id(plugin: str, name: str) -> str:
    plugin_clean = re.sub(r"[^\w]", "", plugin.lower())
    name_clean = re.sub(r"[^\w\s-]", "", name.lower())
    name_clean = re.sub(r"\s+", "_", name_clean.strip())
    return f"{plugin_clean}__{name_clean}"


def _guess_category_from_path(path: Path) -> str:
    """Try to guess category from folder name."""
    parts = [p.lower() for p in path.parts]
    category_keywords = {
        "bass": "bass", "lead": "lead", "leads": "lead",
        "pad": "pad", "pads": "pad", "keys": "keys",
        "drums": "drums", "fx": "fx", "effects": "fx",
        "arp": "arp", "seq": "arp", "vocal": "vocal",
    }
    for part in reversed(parts):
        if part in category_keywords:
            return category_keywords[part]
    return ""


def scan_fxp(
    search_paths: list[Path] | None = None,
) -> list[PresetRecord]:
    """Scan generic VST2 .fxp/.fxb presets.

    Args:
        search_paths: Directories to search (uses defaults if None).

    Returns:
        List of PresetRecords.
    """
    paths = search_paths or FXP_SEARCH_PATHS
    records: list[PresetRecord] = []

    for base_path in paths:
        if not base_path.exists():
            continue
        for root, _dirs, files in os.walk(str(base_path)):
            for fname in sorted(files):
                ext = fname.lower().rsplit(".", 1)[-1] if "." in fname else ""
                if ext not in ("fxp", "fxb"):
                    continue

                name = fname.rsplit(".", 1)[0]
                full_path = Path(root) / fname

                # Try to determine plugin from parent dirs
                rel = full_path.relative_to(base_path)
                parts = list(rel.parts)
                plugin = parts[0] if len(parts) > 1 else "Unknown"
                category = _guess_category_from_path(full_path)

                records.append(PresetRecord(
                    id=_make_id(plugin, name),
                    name=name,
                    plugin=plugin,
                    category=category,
                    library="VST2",
                    description=f"{name}, {plugin}",
                    source_path=str(full_path),
                ))

    logger.info("Scanned %d generic .fxp/.fxb presets", len(records))
    return records


def scan_vstpreset(
    search_path: Path | None = None,
) -> list[PresetRecord]:
    """Scan VST3 .vstpreset files.

    Standard location: ~/Documents/VST3 Presets/<Vendor>/<Plugin>/*.vstpreset

    Args:
        search_path: Override search path.

    Returns:
        List of PresetRecords.
    """
    base = search_path or VST3_PRESET_PATH
    if not base.exists():
        logger.info("VST3 presets path not found: %s", base)
        return []

    records: list[PresetRecord] = []

    for root, _dirs, files in os.walk(str(base)):
        for fname in sorted(files):
            if not fname.lower().endswith(".vstpreset"):
                continue

            name = fname[:-10]  # strip .vstpreset
            full_path = Path(root) / fname

            # VST3 structure: <Vendor>/<Plugin>/<Category>/<Preset>.vstpreset
            rel = full_path.relative_to(base)
            parts = list(rel.parts)
            vendor = parts[0] if len(parts) > 1 else ""
            plugin = parts[1] if len(parts) > 2 else vendor
            category = _guess_category_from_path(full_path)
            subcategory = parts[2] if len(parts) > 3 else ""

            records.append(PresetRecord(
                id=_make_id(plugin, name),
                name=name,
                plugin=plugin,
                category=category,
                subcategory=subcategory,
                library=f"VST3 {vendor}" if vendor else "VST3",
                description=f"{name}, {plugin}, {vendor}".rstrip(", "),
                source_path=str(full_path),
            ))

    logger.info("Scanned %d .vstpreset files", len(records))
    return records
