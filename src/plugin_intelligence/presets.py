"""Preset file manager — scan, search, and .adg template creation.

READ-ONLY for user directories (E:\\Music, Ableton User Library).
New .adg files are created ONLY in ableton-mcp/data/presets/.
"""

import gzip
import os
import sqlite3
import time
from pathlib import Path
from typing import Any

from src.shared.logger import get_logger

logger = get_logger(__name__)

# Preset file extensions to scan
PRESET_EXTENSIONS = {".fxp", ".fxb", ".vstpreset", ".adg"}

# Minimal Ableton .adg XML template for VST2 plugins
_ADG_VST2_TEMPLATE = """\
<?xml version="1.0" encoding="UTF-8"?>
<Ableton MajorVersion="5" MinorVersion="11.0" SchemaChangeCount="3" Creator="ableton-mcp">
  <GroupDevicePreset>
    <PluginDesc>
      <VstPluginInfo>
        <PlugName Value="{plugin_name}" />
        <Path Value="{plugin_path}" />
        <PluginId Value="0" />
        <Preset />
      </VstPluginInfo>
    </PluginDesc>
  </GroupDevicePreset>
</Ableton>
"""

# Minimal Ableton .adg XML template for VST3 plugins
_ADG_VST3_TEMPLATE = """\
<?xml version="1.0" encoding="UTF-8"?>
<Ableton MajorVersion="5" MinorVersion="11.0" SchemaChangeCount="3" Creator="ableton-mcp">
  <GroupDevicePreset>
    <PluginDesc>
      <Vst3PluginInfo>
        <PlugName Value="{plugin_name}" />
        <Path Value="{plugin_path}" />
        <Preset />
      </Vst3PluginInfo>
    </PluginDesc>
  </GroupDevicePreset>
</Ableton>
"""


class PresetManager:
    """Scans preset files, stores metadata in SQLite, creates .adg templates.

    All scan operations are READ-ONLY on source directories.
    New .adg files are only written to the configured output directory.
    """

    def __init__(
        self,
        db_path: str = "data/plugin_db.sqlite",
        presets_output_dir: str = "data/presets",
    ) -> None:
        self._db_path = db_path
        self._presets_dir = presets_output_dir

        db_dir = os.path.dirname(self._db_path)
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)
        os.makedirs(self._presets_dir, exist_ok=True)

        self._conn = sqlite3.connect(self._db_path)
        self._conn.row_factory = sqlite3.Row
        self._ensure_db()

    def close(self) -> None:
        """Close the SQLite connection."""
        if self._conn:
            self._conn.close()
            self._conn = None  # type: ignore[assignment]

    def _ensure_db(self) -> None:
        """Create the presets table if it doesn't exist."""
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS presets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                path TEXT NOT NULL UNIQUE,
                extension TEXT NOT NULL,
                plugin_name TEXT DEFAULT '',
                parent_dir TEXT DEFAULT '',
                size_mb REAL DEFAULT 0.0,
                source TEXT DEFAULT '',
                scanned_at REAL NOT NULL
            )
        """)
        self._conn.commit()

    # --- Scanning (READ-ONLY) ---

    def scan_presets(
        self,
        plugin_name: str,
        search_paths: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        """Scan directories for preset files matching a plugin name.

        READ-ONLY: does not modify any files in search_paths.

        Args:
            plugin_name: Plugin name to associate with found presets.
            search_paths: Directories to scan. If None, returns empty list.

        Returns:
            List of preset dicts: {name, path, extension, plugin_name, parent_dir, size_mb}.
        """
        if not search_paths:
            return []

        results: list[dict[str, Any]] = []
        plugin_lower = plugin_name.lower()

        for dir_path in search_paths:
            p = Path(dir_path)
            if not p.exists() or not p.is_dir():
                logger.debug("Preset path does not exist, skipping: %s", dir_path)
                continue

            for file_path in p.rglob("*"):
                if file_path.suffix.lower() not in PRESET_EXTENSIONS:
                    continue
                if not file_path.is_file():
                    continue

                # Match preset to plugin by directory or filename
                path_lower = str(file_path).lower()
                if plugin_lower not in path_lower and plugin_lower not in file_path.stem.lower():
                    continue

                try:
                    stat = file_path.stat()
                    results.append({
                        "name": file_path.stem,
                        "path": str(file_path),
                        "extension": file_path.suffix.lower(),
                        "plugin_name": plugin_name,
                        "parent_dir": file_path.parent.name,
                        "size_mb": round(stat.st_size / (1024 * 1024), 2),
                    })
                except OSError as e:
                    logger.warning("Cannot stat %s: %s", file_path, e)

        logger.info("Scanned presets for '%s': %d found", plugin_name, len(results))
        self._cache_presets(results, source="scan")
        return results

    def scan_all_presets(
        self, search_paths: list[str]
    ) -> list[dict[str, Any]]:
        """Scan directories for ALL preset files (not filtered by plugin).

        Args:
            search_paths: Directories to scan.

        Returns:
            List of all preset dicts found.
        """
        results: list[dict[str, Any]] = []

        for dir_path in search_paths:
            p = Path(dir_path)
            if not p.exists() or not p.is_dir():
                continue

            for file_path in p.rglob("*"):
                if file_path.suffix.lower() not in PRESET_EXTENSIONS:
                    continue
                if not file_path.is_file():
                    continue

                try:
                    stat = file_path.stat()
                    # Guess plugin name from parent directory
                    plugin_guess = _guess_plugin_from_path(file_path)
                    results.append({
                        "name": file_path.stem,
                        "path": str(file_path),
                        "extension": file_path.suffix.lower(),
                        "plugin_name": plugin_guess,
                        "parent_dir": file_path.parent.name,
                        "size_mb": round(stat.st_size / (1024 * 1024), 2),
                    })
                except OSError as e:
                    logger.warning("Cannot stat %s: %s", file_path, e)

        logger.info("Scanned all presets: %d found in %d paths", len(results), len(search_paths))
        self._cache_presets(results, source="scan")
        return results

    # --- Search ---

    def find_preset(self, query: str) -> list[dict[str, Any]]:
        """Search presets by name or plugin name (case-insensitive partial match).

        Args:
            query: Search string.

        Returns:
            List of matching preset dicts.
        """
        rows = self._conn.execute(
            """SELECT * FROM presets
               WHERE LOWER(name) LIKE LOWER(?) OR LOWER(plugin_name) LIKE LOWER(?)
               ORDER BY name""",
            (f"%{query}%", f"%{query}%"),
        ).fetchall()
        return [dict(r) for r in rows]

    def list_presets(self, plugin_name: str | None = None) -> list[dict[str, Any]]:
        """List presets, optionally filtered by plugin name.

        Args:
            plugin_name: If provided, filter by this plugin (case-insensitive).

        Returns:
            List of preset dicts.
        """
        if plugin_name:
            rows = self._conn.execute(
                "SELECT * FROM presets WHERE LOWER(plugin_name) LIKE LOWER(?) ORDER BY name",
                (f"%{plugin_name}%",),
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM presets ORDER BY name"
            ).fetchall()
        return [dict(r) for r in rows]

    def get_preset_info(self, preset_id: int) -> dict[str, Any] | None:
        """Get preset info by ID."""
        row = self._conn.execute(
            "SELECT * FROM presets WHERE id = ?", (preset_id,)
        ).fetchone()
        return dict(row) if row else None

    # --- .adg Template Creation ---

    def create_adg_template(
        self,
        plugin_name: str,
        plugin_path: str,
        plugin_format: str = "vst2",
    ) -> str:
        """Create a minimal .adg file that references a VST plugin.

        This is the VST loading workaround: Ableton can load .adg files which
        instantiate the referenced VST plugin.

        Files are ONLY created in the configured presets_output_dir.

        Args:
            plugin_name: Human-readable plugin name.
            plugin_path: Full path to the VST file.
            plugin_format: "vst2" or "vst3".

        Returns:
            Path to the created .adg file.
        """
        safe_name = _sanitize_filename(plugin_name)
        adg_path = os.path.join(self._presets_dir, f"{safe_name}.adg")

        if plugin_format == "vst3":
            xml = _ADG_VST3_TEMPLATE.format(
                plugin_name=plugin_name,
                plugin_path=plugin_path,
            )
        else:
            xml = _ADG_VST2_TEMPLATE.format(
                plugin_name=plugin_name,
                plugin_path=plugin_path,
            )

        with gzip.open(adg_path, "wb") as f:
            f.write(xml.encode("utf-8"))

        logger.info("Created .adg template: %s", adg_path)

        # Also cache this created preset
        self._cache_presets(
            [{
                "name": safe_name,
                "path": adg_path,
                "extension": ".adg",
                "plugin_name": plugin_name,
                "parent_dir": os.path.basename(self._presets_dir),
                "size_mb": round(os.path.getsize(adg_path) / (1024 * 1024), 2),
            }],
            source="generated",
        )

        return adg_path

    def list_adg_templates(self) -> list[dict[str, Any]]:
        """List all generated .adg templates in the output directory.

        Returns:
            List of dicts with name, path, size info.
        """
        results: list[dict[str, Any]] = []
        presets_path = Path(self._presets_dir)
        if not presets_path.exists():
            return results

        for f in presets_path.glob("*.adg"):
            if f.is_file():
                results.append({
                    "name": f.stem,
                    "path": str(f),
                    "size_mb": round(f.stat().st_size / (1024 * 1024), 2),
                })
        return results

    def read_adg_template(self, adg_path: str) -> str | None:
        """Read and decompress an .adg file to get the XML content.

        Args:
            adg_path: Path to the .adg file.

        Returns:
            XML string or None if file doesn't exist.
        """
        p = Path(adg_path)
        if not p.exists() or not p.is_file():
            return None
        try:
            with gzip.open(str(p), "rb") as f:
                return f.read().decode("utf-8")
        except (gzip.BadGzipFile, OSError) as e:
            logger.warning("Cannot read .adg: %s — %s", adg_path, e)
            return None

    # --- Cache ---

    def _cache_presets(self, presets: list[dict[str, Any]], source: str = "") -> None:
        """Write preset metadata to SQLite."""
        now = time.time()
        self._conn.executemany(
            """INSERT OR REPLACE INTO presets
               (name, path, extension, plugin_name, parent_dir, size_mb, source, scanned_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            [
                (
                    p["name"],
                    p["path"],
                    p["extension"],
                    p.get("plugin_name", ""),
                    p.get("parent_dir", ""),
                    p.get("size_mb", 0.0),
                    source,
                    now,
                )
                for p in presets
            ],
        )
        self._conn.commit()

    def clear_cache(self) -> None:
        """Clear all cached preset metadata."""
        self._conn.execute("DELETE FROM presets")
        self._conn.commit()
        logger.info("Preset cache cleared")

    def count(self) -> dict[str, int]:
        """Get preset count summary."""
        total = self._conn.execute("SELECT COUNT(*) FROM presets").fetchone()[0]
        generated = self._conn.execute(
            "SELECT COUNT(*) FROM presets WHERE source = 'generated'"
        ).fetchone()[0]
        scanned = self._conn.execute(
            "SELECT COUNT(*) FROM presets WHERE source = 'scan'"
        ).fetchone()[0]
        return {"total": total, "generated": generated, "scanned": scanned}


# --- Helpers ---


def _sanitize_filename(name: str) -> str:
    """Remove characters unsafe for filenames."""
    unsafe = '<>:"/\\|?*'
    result = name
    for ch in unsafe:
        result = result.replace(ch, "_")
    return result.strip()


def _guess_plugin_from_path(file_path: Path) -> str:
    """Try to guess plugin name from the preset file's directory structure."""
    # Common pattern: presets organized in folders named after plugins
    # e.g., E:\Music\Serum\Presets\Bass\Deep Bass.fxp → "Serum"
    parts = file_path.parts
    for part in parts:
        lower = part.lower()
        if lower in {
            "serum", "omnisphere", "vital", "diva", "keyscape", "trilian",
            "fabfilter", "valhalla", "izotope", "waves", "soundtoys",
            "arturia", "softube", "eventide", "antares", "melodyne",
            "kilohearts", "melda", "xo", "ana2",
        }:
            return part
    return file_path.parent.name
