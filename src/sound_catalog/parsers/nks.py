"""NKS (.nksf) preset parser — used by Arturia V Collection + others.

NKS (Native Kontrol Standard) files are RIFF containers with embedded
metadata: name, vendor, types (categories), characters (tags).
"""

import os
import re
from pathlib import Path
from typing import Any

from src.shared.logger import get_logger
from src.sound_catalog.preset_record import PresetRecord

logger = get_logger(__name__)

ARTURIA_SEARCH_PATHS = [
    Path(r"C:\ProgramData\Arturia"),
    Path(r"E:\Music\Arturia.V.Collection.9.v9.1.0-R2R\Arturia"),
]

# NKS type -> standard category
NKS_TYPE_MAP: dict[str, str] = {
    "bass": "bass", "lead": "lead", "pad": "pad", "keys": "keys",
    "organ": "keys", "piano": "keys", "electric piano": "keys",
    "strings": "pad", "brass": "lead", "woodwind": "lead",
    "drum": "drums", "percussion": "drums", "fx": "fx",
    "synth": "lead", "arp": "arp", "sequence": "arp",
    "pluck": "lead", "picked": "lead", "mallet": "keys",
    "vocal": "vocal", "voice": "vocal", "choir": "vocal",
    "guitar": "keys", "bell": "keys",
}


def _make_id(plugin: str, name: str) -> str:
    plugin_clean = re.sub(r"[^\w]", "", plugin.lower())
    name_clean = re.sub(r"[^\w\s-]", "", name.lower())
    name_clean = re.sub(r"\s+", "_", name_clean.strip())
    return f"{plugin_clean}__{name_clean}"


def _extract_nks_metadata(filepath: Path) -> dict[str, Any]:
    """Extract metadata from NKS RIFF file.

    Reads the RIFF structure to find text chunks containing
    preset name, types, characters, and vendor info.
    """
    meta: dict[str, Any] = {"name": "", "types": [], "characters": [], "vendor": ""}
    try:
        with open(str(filepath), "rb") as f:
            data = f.read(min(os.path.getsize(str(filepath)), 4096))

        # Decode as latin-1 to find readable text chunks
        text = data.decode("latin-1", errors="replace")

        # Find key-value pairs in NKS metadata
        # Pattern: field name followed by its value
        fields = ["name", "vendor", "author", "comment", "bankchain",
                  "types", "characters", "modes", "deviceType"]

        for i, field in enumerate(fields):
            idx = text.find(field + "\x00")
            if idx == -1:
                idx = text.find(field)
            if idx == -1:
                continue

            # Value follows after field name + null bytes
            val_start = idx + len(field)
            # Skip null/control bytes to find value
            while val_start < len(text) and ord(text[val_start]) < 32:
                val_start += 1
            # Read until next null or control sequence
            val_end = val_start
            while val_end < len(text) and ord(text[val_end]) >= 32:
                val_end += 1
            value = text[val_start:val_end].strip()

            if field == "name" and value:
                meta["name"] = value
            elif field == "vendor" and value:
                meta["vendor"] = value
            elif field == "types" and value:
                meta["types"].append(value)
                # Look for additional type values
                pos = val_end
                for _ in range(3):
                    while pos < len(text) and ord(text[pos]) < 32:
                        pos += 1
                    end = pos
                    while end < len(text) and ord(text[end]) >= 32:
                        end += 1
                    extra = text[pos:end].strip()
                    if extra and extra not in fields and len(extra) < 50:
                        meta["types"].append(extra)
                    pos = end
            elif field == "characters" and value:
                meta["characters"].append(value)

    except Exception as e:
        logger.debug("Failed to read NKS metadata from %s: %s", filepath, e)

    return meta


def _nks_types_to_category(types: list[str]) -> str:
    """Map NKS types to standard category."""
    for t in types:
        key = t.lower().strip()
        if key in NKS_TYPE_MAP:
            return NKS_TYPE_MAP[key]
        # Partial match
        for pattern, cat in NKS_TYPE_MAP.items():
            if pattern in key:
                return cat
    return ""


def find_nks_presets(search_paths: list[Path] | None = None) -> list[tuple[str, Path]]:
    """Find all .nksf files grouped by plugin.

    Returns:
        List of (plugin_name, nksf_path) tuples.
    """
    paths = search_paths or ARTURIA_SEARCH_PATHS
    results: list[tuple[str, Path]] = []

    for base in paths:
        if not base.exists():
            continue
        for plugin_dir in sorted(base.iterdir()):
            if not plugin_dir.is_dir():
                continue
            plugin_name = plugin_dir.name
            # NKS presets are in Third Party/Native Instruments/presets/
            nks_dir = plugin_dir / "Third Party" / "Native Instruments" / "presets"
            if not nks_dir.exists():
                continue
            for root, _dirs, files in os.walk(str(nks_dir)):
                for fn in sorted(files):
                    if fn.lower().endswith(".nksf"):
                        results.append((plugin_name, Path(root) / fn))

    return results


def scan_nks(
    search_paths: list[Path] | None = None,
    read_metadata: bool = True,
) -> list[PresetRecord]:
    """Scan all NKS (.nksf) presets.

    Args:
        search_paths: Override search paths.
        read_metadata: If True, parse RIFF metadata for types/characters.
            If False, use filename only (much faster for large collections).

    Returns:
        List of PresetRecords.
    """
    nks_files = find_nks_presets(search_paths)
    if not nks_files:
        logger.info("No NKS presets found")
        return []

    seen_ids: set[str] = set()
    records: list[PresetRecord] = []
    for plugin_name, nksf_path in nks_files:
        name = nksf_path.stem
        category = ""
        characters: list[str] = []

        if read_metadata:
            meta = _extract_nks_metadata(nksf_path)
            if meta["name"]:
                name = meta["name"]
            if meta["types"]:
                category = _nks_types_to_category(meta["types"])
            characters = meta.get("characters", [])

        rid = _make_id(plugin_name, name)
        if rid in seen_ids:
            continue
        seen_ids.add(rid)

        desc_parts = [name, plugin_name, "Arturia"]
        if category:
            desc_parts.append(category)
        if characters:
            desc_parts.extend(characters[:3])

        records.append(PresetRecord(
            id=rid,
            name=name,
            plugin=plugin_name,
            category=category,
            library="Arturia V Collection",
            description=", ".join(desc_parts),
            tags=characters,
            source_path=str(nksf_path),
        ))

    logger.info("Scanned %d NKS presets from %d plugins", len(records), len({r.plugin for r in records}))
    return records
