"""Serum preset scanner.

Scans Xfer Serum .fxp preset files. Category is derived from
the parent folder name (Bass, Leads, Pads, etc.).

Standard path: ~/Documents/Xfer/Serum Presets/Presets/<Category>/*.fxp
"""

import os
import re
from pathlib import Path

from src.shared.logger import get_logger
from src.sound_catalog.preset_record import PresetRecord

logger = get_logger(__name__)

SERUM_SEARCH_PATHS = [
    Path.home() / "Documents" / "Xfer" / "Serum Presets",
    Path(r"C:\ProgramData\Xfer\Serum Presets"),
]

# Folder name → standard category
SERUM_CATEGORY_MAP: dict[str, str] = {
    "bass": "bass",
    "bass (hard)": "bass",
    "leads": "lead",
    "pads": "pad",
    "plucked": "lead",
    "seq": "arp",
    "synth": "lead",
    "fx": "fx",
    "misc": "fx",
    "keys": "keys",
    "drums": "drums",
    "user": "other",
}


def _make_id(name: str) -> str:
    clean = re.sub(r"[^\w\s-]", "", name.lower())
    clean = re.sub(r"\s+", "_", clean.strip())
    return f"serum__{clean}"


def find_serum_path(extra_paths: list[Path] | None = None) -> Path | None:
    """Find Serum presets directory."""
    search = list(SERUM_SEARCH_PATHS)
    if extra_paths:
        search.extend(extra_paths)
    for p in search:
        presets = p / "Presets"
        if presets.exists():
            return p
    return None


def scan_serum(
    serum_path: Path | None = None,
    extra_paths: list[Path] | None = None,
) -> list[PresetRecord]:
    """Scan all Serum .fxp presets.

    Args:
        serum_path: Explicit path to Serum Presets dir.
        extra_paths: Additional search paths.

    Returns:
        List of PresetRecords.
    """
    if serum_path is None:
        serum_path = find_serum_path(extra_paths)
    if serum_path is None:
        logger.warning("Serum presets not found")
        return []

    presets_dir = serum_path / "Presets"
    if not presets_dir.exists():
        logger.warning("Serum Presets dir not found: %s", presets_dir)
        return []

    records: list[PresetRecord] = []

    for category_dir in sorted(presets_dir.iterdir()):
        if not category_dir.is_dir():
            continue
        cat_name = category_dir.name
        category = SERUM_CATEGORY_MAP.get(cat_name.lower(), cat_name.lower())

        for root, _dirs, files in os.walk(str(category_dir)):
            rel_root = Path(root).relative_to(category_dir)
            subcategory = str(rel_root) if str(rel_root) != "." else ""

            for fname in sorted(files):
                if not fname.lower().endswith(".fxp"):
                    continue
                name = fname[:-4]  # strip .fxp
                desc = f"{name}, {cat_name}, Serum"
                if subcategory:
                    desc += f", {subcategory}"

                records.append(PresetRecord(
                    id=_make_id(name),
                    name=name,
                    plugin="Serum",
                    category=category,
                    subcategory=subcategory,
                    library="Serum Factory" if cat_name.lower() != "user" else "Serum User",
                    description=desc,
                    source_path=os.path.join(root, fname),
                ))

    logger.info("Scanned %d Serum presets", len(records))
    return records
