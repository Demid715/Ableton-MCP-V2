"""Ableton native preset scanner (.adv, .adg files).

Scans Ableton User Library and Packs for native presets.
"""

import os
import re
from pathlib import Path

from src.shared.logger import get_logger
from src.sound_catalog.preset_record import PresetRecord

logger = get_logger(__name__)

ABLETON_USER_LIBRARY = Path.home() / "Documents" / "Ableton" / "User Library"

# Ableton native device categories by folder name
ABLETON_CATEGORY_MAP: dict[str, str] = {
    "bass": "bass",
    "drums": "drums",
    "keys": "keys",
    "lead": "lead",
    "leads": "lead",
    "pad": "pad",
    "pads": "pad",
    "strings": "pad",
    "fx": "fx",
    "effects": "fx",
    "synths": "lead",
    "instruments": "lead",
}


def _make_id(device: str, name: str) -> str:
    dev_clean = re.sub(r"[^\w]", "", device.lower())
    name_clean = re.sub(r"[^\w\s-]", "", name.lower())
    name_clean = re.sub(r"\s+", "_", name_clean.strip())
    return f"ableton_{dev_clean}__{name_clean}"


def scan_ableton_native(
    user_library: Path | None = None,
) -> list[PresetRecord]:
    """Scan Ableton User Library for .adv and .adg presets.

    Args:
        user_library: Override User Library path.

    Returns:
        List of PresetRecords.
    """
    base = user_library or ABLETON_USER_LIBRARY
    if not base.exists():
        logger.info("Ableton User Library not found: %s", base)
        return []

    records: list[PresetRecord] = []

    for root, _dirs, files in os.walk(str(base)):
        for fname in sorted(files):
            ext = fname.lower().rsplit(".", 1)[-1] if "." in fname else ""
            if ext not in ("adv", "adg"):
                continue

            name = fname.rsplit(".", 1)[0]
            full_path = Path(root) / fname

            # Determine device/category from path
            rel = full_path.relative_to(base)
            parts = list(rel.parts)
            device = parts[0] if parts else "Unknown"
            category = ""
            for part in parts:
                if part.lower() in ABLETON_CATEGORY_MAP:
                    category = ABLETON_CATEGORY_MAP[part.lower()]
                    break

            records.append(PresetRecord(
                id=_make_id(device, name),
                name=name,
                plugin=f"Ableton {device}",
                category=category,
                library="Ableton User Library",
                description=f"{name}, Ableton {device}",
                source_path=str(full_path),
            ))

    logger.info("Scanned %d Ableton native presets", len(records))
    return records
