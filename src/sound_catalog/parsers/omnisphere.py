"""Spectrasonics STEAM .db XML parser (Omnisphere, Keyscape, Trilian).

Parses STEAM .db files (XML index + binary data).
Extracts preset names, categories, subcategories, and library info.

STEAM .db format:
  <FileSystem>
    <DIR name="Category">           <- top-level = category
      <DIR name="SubCategory">      <- second-level = subcategory/version
        <FILE name="Preset.prt_omn" offset="..." size="..."/>
      </DIR>
    </DIR>
  </FileSystem>
"""

import os
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from src.shared.logger import get_logger
from src.sound_catalog.preset_record import PresetRecord

logger = get_logger(__name__)

# Standard STEAM paths to search
STEAM_SEARCH_PATHS = [
    Path(r"C:\ProgramData\Spectrasonics\STEAM"),
    Path(r"D:\Spectrasonics\STEAM"),
    Path(r"E:\Spectrasonics\STEAM"),
    # Non-standard install paths (repacks, custom installs)
    Path(
        r"E:\Music\Spectrasonics Omnisphere 2.8.1c RePack by "
        r"vkDanilov+Libraries+Sonic Extensions\Spectrasonics\STEAM"
    ),
]

# All Spectrasonics instruments in STEAM
STEAM_INSTRUMENTS = ["Omnisphere", "Keyscape", "Trilian"]

# Category normalization: STEAM categories -> standard categories
CATEGORY_MAP: dict[str, str] = {
    # Omnisphere
    "arp + bpm": "arp",
    "arp bpm": "arp",
    "bells and vibes": "keys",
    "bowed colors": "pad",
    "distortion": "fx",
    "electro perc": "drums",
    "electronic mayhem": "fx",
    "ethnic world": "keys",
    "guitars": "keys",
    "hits and bits": "fx",
    "human voices": "vocal",
    "keyboards": "keys",
    "noisescapes": "fx",
    "organs": "keys",
    "pads + strings": "pad",
    "pads": "pad",
    "strings": "pad",
    "percussive organic": "drums",
    "retro land": "keys",
    "string machines": "pad",
    "synth bass": "bass",
    "synth long": "lead",
    "synth mono": "lead",
    "synth poly": "lead",
    "synth short": "lead",
    "textures playable": "pad",
    "textures soundscape": "pad",
    "transition effects": "fx",
    "trons and optical": "keys",
    # Keyscape
    "acoustic pianos": "keys",
    "electric pianos": "keys",
    "clavinet": "keys",
    "mallets": "keys",
    "creative": "keys",
    "patches": "keys",
    # Trilian
    "acoustic bass": "bass",
    "electric bass": "bass",
    "synth basses": "bass",
    "sub basses": "bass",
    "multi": "bass",
    # Generic
    "bass": "bass",
    "lead": "lead",
    "pad": "pad",
    "fx": "fx",
    "drums": "drums",
    "keys": "keys",
}


def _make_id(instrument: str, name: str) -> str:
    """Create a unique ID from instrument and preset name."""
    inst = re.sub(r"[^\w]", "", instrument.lower())
    clean = re.sub(r"[^\w\s-]", "", name.lower())
    clean = re.sub(r"\s+", "_", clean.strip())
    return f"{inst}__{clean}"


def _normalize_category(steam_category: str) -> str:
    """Map STEAM category name to standard category."""
    key = steam_category.lower().strip()
    return CATEGORY_MAP.get(key, key)


def _generate_description(name: str, category: str, subcategory: str, instrument: str, library: str) -> str:
    """Generate a text description for embedding."""
    parts = [name]
    if category:
        parts.append(category)
    if subcategory:
        parts.append(subcategory)
    parts.append(instrument)
    if library:
        parts.append(library)
    return ", ".join(parts)


def find_steam_path(extra_paths: list[Path] | None = None) -> Path | None:
    """Find the STEAM installation directory.

    Args:
        extra_paths: Additional paths to search.

    Returns:
        Path to STEAM dir or None.
    """
    search = list(STEAM_SEARCH_PATHS)
    if extra_paths:
        search.extend(extra_paths)

    for p in search:
        for instrument in STEAM_INSTRUMENTS:
            patches = p / instrument / "Settings Library" / "Patches"
            if patches.exists():
                return p

    return None


def find_db_files(steam_path: Path) -> list[tuple[str, Path]]:
    """Find all patch .db files for all STEAM instruments.

    Returns:
        List of (instrument_name, db_path) tuples.
    """
    db_files: list[tuple[str, Path]] = []

    for instrument in STEAM_INSTRUMENTS:
        # Factory/3rd party patches
        patches_dir = steam_path / instrument / "Settings Library" / "Patches"
        if patches_dir.exists():
            for root, _dirs, files in os.walk(str(patches_dir)):
                for f in files:
                    if f.endswith(".db"):
                        db_files.append((instrument, Path(root) / f))

    # Sonic Extensions (Omnisphere only)
    se_dir = steam_path / "Sonic Extensions"
    if se_dir.exists():
        for ext_name in os.listdir(str(se_dir)):
            ext_patches = se_dir / ext_name / "Settings Library" / "Patches"
            if ext_patches.exists():
                for root, _dirs, files in os.walk(str(ext_patches)):
                    for f in files:
                        if f.endswith(".db"):
                            db_files.append(("Omnisphere", Path(root) / f))

    return db_files


def _read_xml_index(db_path: Path) -> str:
    """Read XML index from .db file (stops at </FileSystem>)."""
    lines: list[str] = []
    with open(str(db_path), "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            lines.append(line)
            if "</FileSystem>" in line:
                break
    return "".join(lines)


def parse_db_file(db_path: Path, instrument: str = "Omnisphere", library_name: str = "") -> list[PresetRecord]:
    """Parse a single STEAM .db file.

    Args:
        db_path: Path to the .db file.
        instrument: Instrument name (Omnisphere, Keyscape, Trilian).
        library_name: Override library name (auto-detected from filename if empty).

    Returns:
        List of PresetRecord objects.
    """
    if not library_name:
        library_name = db_path.stem

    xml_text = _read_xml_index(db_path)
    if not xml_text.strip():
        return []

    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as e:
        logger.warning("Failed to parse %s: %s", db_path, e)
        return []

    records: list[PresetRecord] = []

    for dir1 in root.findall("DIR"):
        category_raw = dir1.get("name", "")
        category = _normalize_category(category_raw)

        for dir2 in dir1.findall("DIR"):
            subcategory = dir2.get("name", "")
            for file_el in dir2.findall("FILE"):
                fname = file_el.get("name", "")
                name = fname.rsplit(".", 1)[0] if "." in fname else fname
                records.append(PresetRecord(
                    id=_make_id(instrument, name),
                    name=name,
                    plugin=instrument,
                    category=category,
                    subcategory=subcategory,
                    library=library_name,
                    description=_generate_description(name, category_raw, subcategory, instrument, library_name),
                    source_path=str(db_path),
                ))

        for file_el in dir1.findall("FILE"):
            fname = file_el.get("name", "")
            name = fname.rsplit(".", 1)[0] if "." in fname else fname
            records.append(PresetRecord(
                id=_make_id(instrument, name),
                name=name,
                plugin=instrument,
                category=category,
                subcategory="",
                library=library_name,
                description=_generate_description(name, category_raw, "", instrument, library_name),
                source_path=str(db_path),
            ))

    logger.info("Parsed %d presets from %s (%s)", len(records), db_path.name, instrument)
    return records


def scan_omnisphere(
    steam_path: Path | None = None,
    extra_paths: list[Path] | None = None,
) -> list[PresetRecord]:
    """Scan all STEAM .db files for all Spectrasonics instruments.

    Args:
        steam_path: Explicit STEAM path (auto-detected if None).
        extra_paths: Additional paths to search for STEAM.

    Returns:
        List of all parsed PresetRecords.
    """
    if steam_path is None:
        steam_path = find_steam_path(extra_paths)
    if steam_path is None:
        logger.warning("STEAM directory not found")
        return []

    db_files = find_db_files(steam_path)
    if not db_files:
        logger.warning("No .db files found in %s", steam_path)
        return []

    logger.info("Found %d .db files in STEAM", len(db_files))

    all_records: list[PresetRecord] = []
    for instrument, db_file in db_files:
        records = parse_db_file(db_file, instrument=instrument)
        all_records.extend(records)

    logger.info("Total STEAM presets: %d", len(all_records))
    return all_records
