"""ALS file parser — read/write Ableton Live 11 .als files (gzip XML).

Provides:
- als_read(path) → lxml ElementTree DOM
- als_write(dom, path) → gzip XML with automatic .bak backup
- Round-trip safe: read → write → Ableton opens without errors
"""

import gzip
import shutil
from pathlib import Path

from lxml import etree

from src.shared.logger import get_logger

logger = get_logger(__name__)

# Ableton Live 11 uses MajorVersion "5"
SUPPORTED_MAJOR_VERSIONS = {"5"}


class ALSParseError(Exception):
    """Raised when an .als file cannot be parsed."""


def als_read(path: str | Path) -> etree._ElementTree:
    """Read an .als file and return the parsed XML DOM.

    Args:
        path: Path to the .als file.

    Returns:
        lxml ElementTree representing the Ableton project.

    Raises:
        ALSParseError: If the file is corrupted, not gzip, or invalid XML.
        FileNotFoundError: If the file doesn't exist.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"ALS file not found: {path}")

    try:
        with gzip.open(path, "rb") as f:
            xml_bytes = f.read()
    except gzip.BadGzipFile as e:
        raise ALSParseError(f"Not a valid gzip file: {path} — {e}") from e
    except OSError as e:
        raise ALSParseError(f"Cannot read file: {path} — {e}") from e

    try:
        root = etree.fromstring(xml_bytes)
        tree = etree.ElementTree(root)
    except etree.XMLSyntaxError as e:
        raise ALSParseError(f"Invalid XML in .als file: {path} — {e}") from e

    # Validate Ableton version
    major_version = root.get("MajorVersion")
    if major_version is not None and major_version not in SUPPORTED_MAJOR_VERSIONS:
        logger.warning(
            "ALS MajorVersion=%s (expected %s) — proceed with caution",
            major_version, SUPPORTED_MAJOR_VERSIONS,
        )

    logger.info("Read .als file: %s (root tag=%s)", path, root.tag)
    return tree


def als_write(tree: etree._ElementTree, path: str | Path) -> Path:
    """Write an lxml ElementTree back to a gzip-compressed .als file.

    Automatically creates a .bak backup of the existing file before overwriting.

    Args:
        tree: lxml ElementTree (from als_read or modified).
        path: Output .als file path.

    Returns:
        Path to the written file.

    Raises:
        ALSParseError: If the tree is invalid or write fails.
    """
    path = Path(path)

    # Create backup if file already exists
    if path.exists():
        backup_path = path.with_suffix(path.suffix + ".bak")
        shutil.copy2(path, backup_path)
        logger.info("Backup created: %s", backup_path)

    try:
        xml_bytes = etree.tostring(
            tree,
            xml_declaration=True,
            encoding="UTF-8",
            pretty_print=False,
        )
    except Exception as e:
        raise ALSParseError(f"Cannot serialize XML: {e}") from e

    try:
        with gzip.open(path, "wb") as f:
            f.write(xml_bytes)
    except OSError as e:
        raise ALSParseError(f"Cannot write file: {path} — {e}") from e

    logger.info("Wrote .als file: %s (%d bytes XML)", path, len(xml_bytes))
    return path


def als_get_version(tree: etree._ElementTree) -> dict[str, str]:
    """Get Ableton version info from the .als DOM.

    Returns:
        Dict with MajorVersion, MinorVersion, SchemaChangeCount, Creator.
    """
    root = tree.getroot()
    return {
        "MajorVersion": root.get("MajorVersion", ""),
        "MinorVersion": root.get("MinorVersion", ""),
        "SchemaChangeCount": root.get("SchemaChangeCount", ""),
        "Creator": root.get("Creator", ""),
    }
