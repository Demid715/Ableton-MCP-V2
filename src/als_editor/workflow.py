"""Save/Reload Workflow + Undo — round-trip editing of .als files.

Workflow:
1. save_project() — save via OSC (Ctrl+S equivalent)
2. get_project_path() — detect .als path
3. Edit XML with als_editor modules
4. als_write() — write modified XML
5. reload_project() — reload in Ableton

Backup history keeps up to 10 versions (.bak.1 ... .bak.10).
als_undo() restores the most recent backup.
"""

import shutil
from pathlib import Path
from typing import Any

from src.als_editor.parser import als_write
from src.shared.logger import get_logger

logger = get_logger(__name__)

MAX_BACKUPS = 10


def get_project_path(search_dir: str | Path | None = None) -> Path | None:
    """Find the .als project file.

    Searches for the most recently modified .als file in the given directory.
    If no directory given, returns None (caller should use OSC or explicit path).

    Args:
        search_dir: Directory to search for .als files.

    Returns:
        Path to .als file, or None if not found.
    """
    if search_dir is None:
        return None

    search_path = Path(search_dir)
    if not search_path.is_dir():
        return None

    als_files = list(search_path.glob("*.als"))
    # Filter out backups
    als_files = [f for f in als_files if ".bak" not in f.name]

    if not als_files:
        return None

    # Return most recently modified
    return max(als_files, key=lambda f: f.stat().st_mtime)


def backup_rotate(als_path: Path) -> Path:
    """Rotate backup history: .bak.1 (newest) → .bak.10 (oldest).

    Args:
        als_path: Path to the .als file.

    Returns:
        Path to the newest backup (.bak.1).
    """
    # Shift existing backups: .bak.9 → .bak.10, .bak.8 → .bak.9, etc.
    for i in range(MAX_BACKUPS, 1, -1):
        older = als_path.parent / f"{als_path.name}.bak.{i}"
        newer = als_path.parent / f"{als_path.name}.bak.{i - 1}"
        if newer.exists():
            if older.exists():
                older.unlink()
            newer.rename(older)

    # Copy current file as .bak.1
    bak1 = als_path.parent / f"{als_path.name}.bak.1"
    shutil.copy2(als_path, bak1)

    logger.info("Backup created: %s", bak1.name)
    return bak1


def als_undo(als_path: Path) -> Path:
    """Restore the most recent backup (.bak.1) over the current .als.

    Args:
        als_path: Path to the .als file.

    Returns:
        Path to the restored file.

    Raises:
        FileNotFoundError: If no backup exists.
    """
    bak1 = als_path.parent / f"{als_path.name}.bak.1"
    if not bak1.exists():
        raise FileNotFoundError(f"No backup found: {bak1}")

    # Save current as .bak.0 (redo point) before restoring
    redo = als_path.parent / f"{als_path.name}.bak.0"
    shutil.copy2(als_path, redo)

    # Restore .bak.1 over current
    shutil.copy2(bak1, als_path)

    # Shift backups down: .bak.2 → .bak.1, .bak.3 → .bak.2, etc.
    for i in range(1, MAX_BACKUPS):
        current = als_path.parent / f"{als_path.name}.bak.{i}"
        next_bak = als_path.parent / f"{als_path.name}.bak.{i + 1}"
        if next_bak.exists():
            shutil.copy2(next_bak, current)
        elif current.exists():
            current.unlink()
            break

    logger.info("Undo: restored from backup, redo saved as .bak.0")
    return als_path


def save_and_backup(als_path: Path, tree: Any) -> Path:
    """Write modified tree to .als with backup rotation.

    Args:
        als_path: Path to the .als file.
        tree: lxml ElementTree to write.

    Returns:
        Path to the written file.
    """
    if als_path.exists():
        backup_rotate(als_path)

    als_write(tree, als_path)
    logger.info("Saved project: %s", als_path.name)
    return als_path


def list_backups(als_path: Path) -> list[dict[str, Any]]:
    """List available backups for an .als file.

    Returns:
        List of {"path": str, "index": int, "size": int} dicts.
    """
    result: list[dict[str, Any]] = []
    for i in range(MAX_BACKUPS + 1):  # 0 = redo, 1-10 = history
        suffix = f".bak.{i}" if i > 0 else ".bak.0"
        bak = als_path.parent / f"{als_path.name}{suffix}"
        if bak.exists():
            result.append({
                "path": str(bak),
                "index": i,
                "size": bak.stat().st_size,
            })
    return result
