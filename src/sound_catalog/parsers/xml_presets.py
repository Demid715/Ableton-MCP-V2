"""XML-based preset parsers for Output, MeldaProduction, iZotope, oeksound.

These plugins store presets as XML files in known directories.
Preset name = filename (without extension), plugin from folder structure.
"""

import os
import re
from pathlib import Path

from src.shared.logger import get_logger
from src.sound_catalog.preset_record import PresetRecord

logger = get_logger(__name__)


def _make_id(vendor: str, plugin: str, name: str) -> str:
    v = re.sub(r"[^\w]", "", vendor.lower())
    p = re.sub(r"[^\w]", "", plugin.lower())
    n = re.sub(r"[^\w\s-]", "", name.lower())
    n = re.sub(r"\s+", "_", n.strip())
    return f"{v}_{p}__{n}"


# -----------------------------------------------------------------------
# Output (Movement, Portal, Thermal)
# -----------------------------------------------------------------------

OUTPUT_PATH = Path(r"C:\ProgramData\Output")
OUTPUT_PLUGIN_CATEGORY: dict[str, str] = {
    "Movement": "fx",
    "Portal": "fx",
    "Thermal": "distortion",
}


def scan_output(search_path: Path | None = None) -> list[PresetRecord]:
    """Scan Output plugin presets (.xml)."""
    base = search_path or OUTPUT_PATH
    if not base.exists():
        return []

    records: list[PresetRecord] = []
    for plugin_dir in sorted(base.iterdir()):
        if not plugin_dir.is_dir():
            continue
        plugin_name = plugin_dir.name
        category = OUTPUT_PLUGIN_CATEGORY.get(plugin_name, "fx")

        for root, _dirs, files in os.walk(str(plugin_dir)):
            for fn in sorted(files):
                if not fn.lower().endswith(".xml"):
                    continue
                name = fn[:-4]
                records.append(PresetRecord(
                    id=_make_id("output", plugin_name, name),
                    name=name,
                    plugin=f"Output {plugin_name}",
                    category=category,
                    library="Output",
                    description=f"{name}, Output {plugin_name}, {category}",
                    source_path=os.path.join(root, fn),
                ))

    logger.info("Scanned %d Output presets", len(records))
    return records


# -----------------------------------------------------------------------
# MeldaProduction
# -----------------------------------------------------------------------

MELDA_PATHS = [
    Path(r"C:\ProgramData\MeldaProduction"),
    Path.home() / "AppData" / "Roaming" / "MeldaProduction",
]


def scan_melda(search_paths: list[Path] | None = None) -> list[PresetRecord]:
    """Scan MeldaProduction presets (.xml)."""
    paths = search_paths or MELDA_PATHS
    records: list[PresetRecord] = []
    seen_ids: set[str] = set()

    for base in paths:
        if not base.exists():
            continue
        for root, _dirs, files in os.walk(str(base)):
            for fn in sorted(files):
                if not fn.lower().endswith(".xml"):
                    continue
                name = fn[:-4]
                filepath = Path(root)

                # Plugin from parent folder
                rel = filepath.relative_to(base)
                parts = list(rel.parts)
                plugin = parts[0] if parts else "Melda"

                rid = _make_id("melda", plugin, name)
                if rid in seen_ids:
                    continue
                seen_ids.add(rid)

                records.append(PresetRecord(
                    id=rid,
                    name=name,
                    plugin=plugin,
                    category="effect",
                    library="MeldaProduction",
                    description=f"{name}, {plugin}, MeldaProduction",
                    source_path=os.path.join(root, fn),
                ))

    logger.info("Scanned %d MeldaProduction presets", len(records))
    return records


# -----------------------------------------------------------------------
# iZotope
# -----------------------------------------------------------------------

IZOTOPE_PATH = Path.home() / "Documents" / "iZotope"
IZOTOPE_PLUGIN_CATEGORY: dict[str, str] = {
    "Ozone": "mastering",
    "Nectar": "vocal",
    "RX": "restoration",
    "Trash": "distortion",
    "Stutter Edit": "fx",
}


def scan_izotope(search_path: Path | None = None) -> list[PresetRecord]:
    """Scan iZotope presets (.xml)."""
    base = search_path or IZOTOPE_PATH
    if not base.exists():
        return []

    records: list[PresetRecord] = []
    for root, _dirs, files in os.walk(str(base)):
        for fn in sorted(files):
            if not fn.lower().endswith(".xml"):
                continue
            name = fn[:-4]
            filepath = Path(root)
            rel = filepath.relative_to(base)
            parts = list(rel.parts)
            plugin = parts[0] if parts else "iZotope"

            # Determine category
            category = "effect"
            for key, cat in IZOTOPE_PLUGIN_CATEGORY.items():
                if key.lower() in plugin.lower():
                    category = cat
                    break

            records.append(PresetRecord(
                id=_make_id("izotope", plugin, name),
                name=name,
                plugin=plugin,
                category=category,
                library="iZotope",
                description=f"{name}, {plugin}, iZotope, {category}",
                source_path=os.path.join(root, fn),
            ))

    logger.info("Scanned %d iZotope presets", len(records))
    return records


# -----------------------------------------------------------------------
# oeksound (soothe2, spiff)
# -----------------------------------------------------------------------

OEKSOUND_PATH = Path(r"C:\ProgramData\oeksound")


def scan_oeksound(search_path: Path | None = None) -> list[PresetRecord]:
    """Scan oeksound presets (.preset XML)."""
    base = search_path or OEKSOUND_PATH
    if not base.exists():
        return []

    records: list[PresetRecord] = []
    for root, _dirs, files in os.walk(str(base)):
        for fn in sorted(files):
            if not fn.lower().endswith(".preset"):
                continue
            name = fn[:-7]  # strip .preset
            filepath = Path(root)
            rel = filepath.relative_to(base)
            parts = list(rel.parts)
            plugin = parts[0] if parts else "oeksound"

            records.append(PresetRecord(
                id=_make_id("oeksound", plugin, name),
                name=name,
                plugin=plugin,
                category="eq" if "soothe" in plugin.lower() else "effect",
                library="oeksound",
                description=f"{name}, {plugin}, oeksound",
                source_path=os.path.join(root, fn),
            ))

    logger.info("Scanned %d oeksound presets", len(records))
    return records
