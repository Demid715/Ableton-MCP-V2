"""u-he preset parser (.h2p text format).

u-he .h2p files are plain text with a metadata header (Author, Description, Usage)
followed by parameter data. Used by Diva, Hive, Zebra, Repro, etc.
"""

import os
import re
from pathlib import Path

from src.shared.logger import get_logger
from src.sound_catalog.preset_record import PresetRecord

logger = get_logger(__name__)

UHE_SEARCH_PATHS = [
    Path(r"E:\Music\u-he.Diva.v1.4.3.9033.CE"),
    Path.home() / "Documents" / "u-he",
    Path(r"C:\ProgramData\u-he"),
]


def _make_id(plugin: str, name: str) -> str:
    plugin_clean = re.sub(r"[^\w]", "", plugin.lower())
    name_clean = re.sub(r"[^\w\s-]", "", name.lower())
    name_clean = re.sub(r"\s+", "_", name_clean.strip())
    return f"{plugin_clean}__{name_clean}"


def _parse_h2p_header(filepath: Path) -> dict[str, str]:
    """Parse metadata from .h2p file header."""
    meta: dict[str, str] = {}
    try:
        with open(str(filepath), "r", encoding="utf-8", errors="replace") as f:
            in_meta = False
            for line in f:
                line = line.strip()
                if line == "/*@Meta":
                    in_meta = True
                    continue
                if line == "*/" and in_meta:
                    break
                if in_meta and ":" in line:
                    key = line.split(":")[0].strip().lower()
                    val = line.split(":", 1)[1].strip().strip("'\"")
                    meta[key] = val
                elif in_meta and line.startswith("'") and line.endswith("'"):
                    # Continuation value
                    val = line.strip("'\"")
                    if meta:
                        last_key = list(meta.keys())[-1]
                        meta[last_key] = val
    except Exception as e:
        logger.debug("Failed to parse h2p header %s: %s", filepath, e)
    return meta


def _guess_category_from_name(name: str) -> str:
    """Guess category from preset name."""
    lower = name.lower()
    if any(w in lower for w in ["bass", "sub", "808"]):
        return "bass"
    if any(w in lower for w in ["pad", "string", "ambient", "atmosphere"]):
        return "pad"
    if any(w in lower for w in ["lead", "solo", "mono"]):
        return "lead"
    if any(w in lower for w in ["key", "piano", "organ", "rhodes", "wurli"]):
        return "keys"
    if any(w in lower for w in ["arp", "seq"]):
        return "arp"
    if any(w in lower for w in ["drum", "perc", "kick", "snare", "hat"]):
        return "drums"
    if any(w in lower for w in ["fx", "noise", "sfx", "sweep"]):
        return "fx"
    return ""


def scan_uhe(
    search_paths: list[Path] | None = None,
) -> list[PresetRecord]:
    """Scan all u-he .h2p presets.

    Args:
        search_paths: Override search paths.

    Returns:
        List of PresetRecords.
    """
    paths = search_paths or UHE_SEARCH_PATHS
    seen_ids: set[str] = set()
    records: list[PresetRecord] = []

    for base in paths:
        if not base.exists():
            continue

        for root, _dirs, files in os.walk(str(base)):
            for fn in sorted(files):
                if not fn.lower().endswith(".h2p"):
                    continue

                filepath = Path(root) / fn
                name = fn[:-4]

                # Detect plugin from path
                rel_parts = filepath.relative_to(base).parts
                plugin = "Diva"  # default
                for part in rel_parts:
                    if part.endswith(".data"):
                        plugin = part.replace(".data", "")
                        break

                # Parse header for description
                meta = _parse_h2p_header(filepath)
                author = meta.get("author", "")
                description = meta.get("description", "")

                # Guess category from path or name
                category = ""
                folder_cat_map = {
                    "bass": "bass", "lead": "lead", "pad": "pad",
                    "pads": "pad", "keys": "keys", "arp": "arp",
                    "fx": "fx", "drums": "drums",
                }
                for part in rel_parts:
                    lower = part.lower()
                    if lower in folder_cat_map:
                        category = folder_cat_map[lower]
                        break
                if not category:
                    category = _guess_category_from_name(name)

                rid = _make_id(plugin, name)
                if rid in seen_ids:
                    continue
                seen_ids.add(rid)

                desc_parts = [name, plugin, "u-he"]
                if category:
                    desc_parts.append(category)
                if description:
                    desc_parts.append(description)
                if author:
                    desc_parts.append(f"by {author}")

                records.append(PresetRecord(
                    id=rid,
                    name=name,
                    plugin=plugin,
                    category=category,
                    library=f"u-he {plugin}",
                    description=", ".join(desc_parts),
                    source_path=str(filepath),
                ))

    logger.info("Scanned %d u-he presets", len(records))
    return records
