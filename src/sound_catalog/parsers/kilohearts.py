"""kiloHearts Phase Plant preset parser (.phaseplant).

Phase Plant stores presets as .phaseplant binary files.
Preset name = filename, category guessed from name/folder.
"""

import os
import re
from pathlib import Path

from src.shared.logger import get_logger
from src.sound_catalog.preset_record import PresetRecord

logger = get_logger(__name__)

KH_SEARCH_PATHS = [
    Path(r"C:\ProgramData\kiloHearts"),
    Path.home() / "Documents" / "kiloHearts",
    Path(r"E:\Music\kiloHearts.Toolbox.Ultimate.v.2.0.7.CE"),
]


def _make_id(name: str) -> str:
    clean = re.sub(r"[^\w\s-]", "", name.lower())
    clean = re.sub(r"\s+", "_", clean.strip())
    return f"phaseplant__{clean}"


def _guess_category(name: str, path_parts: list[str]) -> str:
    """Guess category from name and path."""
    combined = (name + " " + " ".join(path_parts)).lower()
    if any(w in combined for w in ["bass", "sub"]):
        return "bass"
    if any(w in combined for w in ["pad", "ambient", "string"]):
        return "pad"
    if any(w in combined for w in ["lead", "solo"]):
        return "lead"
    if any(w in combined for w in ["key", "piano"]):
        return "keys"
    if any(w in combined for w in ["arp", "seq"]):
        return "arp"
    if any(w in combined for w in ["drum", "perc"]):
        return "drums"
    if any(w in combined for w in ["fx", "sfx", "noise"]):
        return "fx"
    return "lead"  # Phase Plant is primarily a synth


def scan_kilohearts(
    search_paths: list[Path] | None = None,
) -> list[PresetRecord]:
    """Scan kiloHearts Phase Plant presets.

    Args:
        search_paths: Override search paths.

    Returns:
        List of PresetRecords.
    """
    paths = search_paths or KH_SEARCH_PATHS
    records: list[PresetRecord] = []
    seen: set[str] = set()

    for base in paths:
        if not base.exists():
            continue

        for root, _dirs, files in os.walk(str(base)):
            for fn in sorted(files):
                if not fn.lower().endswith(".phaseplant"):
                    continue

                name = fn[:-11]  # strip .phaseplant
                rid = _make_id(name)
                if rid in seen:
                    continue
                seen.add(rid)

                rel_parts = list(Path(root).relative_to(base).parts)
                category = _guess_category(name, rel_parts)

                records.append(PresetRecord(
                    id=rid,
                    name=name,
                    plugin="Phase Plant",
                    category=category,
                    library="kiloHearts",
                    description=f"{name}, Phase Plant, kiloHearts, {category}",
                    source_path=os.path.join(root, fn),
                ))

    logger.info("Scanned %d Phase Plant presets", len(records))
    return records
