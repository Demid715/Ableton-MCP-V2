"""FabFilter .ffp preset parser.

FabFilter stores presets as .ffp files in Documents/FabFilter/Presets/<Plugin>/.
The .ffp format is binary but preset name comes from filename.
"""

import os
import re
from pathlib import Path

from src.shared.logger import get_logger
from src.sound_catalog.preset_record import PresetRecord

logger = get_logger(__name__)

FF_SEARCH_PATHS = [
    Path.home() / "Documents" / "FabFilter" / "Presets",
    Path.home() / "Documents" / "FabFilter",
]

# FabFilter plugin -> category
FF_PLUGIN_CATEGORY: dict[str, str] = {
    "FabFilter Pro-Q 3": "eq",
    "FabFilter Pro-C 2": "compressor",
    "FabFilter Pro-L 2": "limiter",
    "FabFilter Pro-R": "reverb",
    "FabFilter Pro-DS": "deesser",
    "FabFilter Pro-MB": "multiband",
    "FabFilter Pro-G": "gate",
    "FabFilter Saturn 2": "saturation",
    "FabFilter Timeless 3": "delay",
    "FabFilter Volcano 3": "filter",
    "FabFilter Twin 2": "synth",
    "FabFilter Simplon": "filter",
    "FabFilter One": "synth",
    "FabFilter Micro": "filter",
}


def _make_id(plugin: str, name: str) -> str:
    plugin_clean = re.sub(r"[^\w]", "", plugin.lower())
    name_clean = re.sub(r"[^\w\s-]", "", name.lower())
    name_clean = re.sub(r"\s+", "_", name_clean.strip())
    return f"{plugin_clean}__{name_clean}"


def scan_fabfilter(
    search_paths: list[Path] | None = None,
) -> list[PresetRecord]:
    """Scan FabFilter .ffp presets.

    Args:
        search_paths: Override search paths.

    Returns:
        List of PresetRecords.
    """
    paths = search_paths or FF_SEARCH_PATHS
    records: list[PresetRecord] = []

    for base in paths:
        if not base.exists():
            continue

        for plugin_dir in sorted(base.iterdir()):
            if not plugin_dir.is_dir():
                continue

            plugin_name = plugin_dir.name
            category = FF_PLUGIN_CATEGORY.get(plugin_name, "effect")

            for root, _dirs, files in os.walk(str(plugin_dir)):
                rel_root = Path(root).relative_to(plugin_dir)
                subcategory = str(rel_root) if str(rel_root) != "." else ""

                for fn in sorted(files):
                    if not fn.lower().endswith(".ffp"):
                        continue

                    name = fn[:-4]
                    desc_parts = [name, plugin_name, "FabFilter", category]
                    if subcategory:
                        desc_parts.append(subcategory)

                    records.append(PresetRecord(
                        id=_make_id(plugin_name, name),
                        name=name,
                        plugin=plugin_name,
                        category=category,
                        subcategory=subcategory,
                        library="FabFilter",
                        description=", ".join(desc_parts),
                        source_path=os.path.join(root, fn),
                    ))

    logger.info("Scanned %d FabFilter presets", len(records))
    return records
