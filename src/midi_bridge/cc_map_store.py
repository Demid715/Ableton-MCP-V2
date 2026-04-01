"""CC Mapping Store — SQLite storage for MIDI CC → VST parameter mappings.

Stores persistent mappings between MIDI CC numbers and VST plugin parameters.
Uses the existing plugin_db.sqlite or a standalone DB file.
"""

import sqlite3
from pathlib import Path
from typing import Any

from src.shared.logger import get_logger

logger = get_logger(__name__)

DEFAULT_DB_PATH = Path("data/plugin_db.sqlite")

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS midi_cc_maps (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    plugin_name TEXT NOT NULL,
    param_name TEXT NOT NULL,
    channel INTEGER NOT NULL DEFAULT 0,
    cc_number INTEGER NOT NULL,
    min_value REAL NOT NULL DEFAULT 0.0,
    max_value REAL NOT NULL DEFAULT 1.0,
    description TEXT DEFAULT '',
    UNIQUE(plugin_name, param_name, channel)
)
"""


class CCMapStore:
    """CRUD for MIDI CC → parameter mappings in SQLite."""

    def __init__(self, db_path: Path | str | None = None) -> None:
        self._db_path = Path(db_path) if db_path else DEFAULT_DB_PATH
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self._db_path))
        self._conn.row_factory = sqlite3.Row
        self._conn.execute(CREATE_TABLE_SQL)
        self._conn.commit()
        logger.info("CC Map Store initialized: %s", self._db_path)

    def create(
        self,
        plugin_name: str,
        param_name: str,
        cc_number: int,
        channel: int = 0,
        min_value: float = 0.0,
        max_value: float = 1.0,
        description: str = "",
    ) -> int:
        """Create a CC mapping.

        Returns:
            ID of the created mapping.

        Raises:
            sqlite3.IntegrityError: If duplicate (plugin, param, channel).
        """
        cursor = self._conn.execute(
            """INSERT INTO midi_cc_maps
               (plugin_name, param_name, channel, cc_number, min_value, max_value, description)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (plugin_name, param_name, channel, cc_number, min_value, max_value, description),
        )
        self._conn.commit()
        row_id = cursor.lastrowid
        logger.info("Created CC map: %s/%s → CC%d (id=%d)", plugin_name, param_name, cc_number, row_id)
        return row_id  # type: ignore[return-value]

    def get(self, map_id: int) -> dict[str, Any] | None:
        """Get a mapping by ID.

        Returns:
            Mapping dict or None if not found.
        """
        row = self._conn.execute(
            "SELECT * FROM midi_cc_maps WHERE id = ?", (map_id,)
        ).fetchone()
        return dict(row) if row else None

    def get_by_cc(self, channel: int, cc_number: int) -> dict[str, Any] | None:
        """Get a mapping by channel + CC number.

        Returns:
            Mapping dict or None.
        """
        row = self._conn.execute(
            "SELECT * FROM midi_cc_maps WHERE channel = ? AND cc_number = ?",
            (channel, cc_number),
        ).fetchone()
        return dict(row) if row else None

    def list_all(self, plugin_name: str | None = None) -> list[dict[str, Any]]:
        """List all mappings, optionally filtered by plugin.

        Args:
            plugin_name: Filter by plugin name (optional).

        Returns:
            List of mapping dicts.
        """
        if plugin_name:
            rows = self._conn.execute(
                "SELECT * FROM midi_cc_maps WHERE plugin_name = ? ORDER BY cc_number",
                (plugin_name,),
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM midi_cc_maps ORDER BY plugin_name, cc_number"
            ).fetchall()
        return [dict(r) for r in rows]

    def delete(self, map_id: int) -> bool:
        """Delete a mapping by ID.

        Returns:
            True if deleted, False if not found.
        """
        cursor = self._conn.execute(
            "DELETE FROM midi_cc_maps WHERE id = ?", (map_id,)
        )
        self._conn.commit()
        deleted = cursor.rowcount > 0
        if deleted:
            logger.info("Deleted CC map id=%d", map_id)
        return deleted

    def delete_by_plugin(self, plugin_name: str) -> int:
        """Delete all mappings for a plugin.

        Returns:
            Number of deleted mappings.
        """
        cursor = self._conn.execute(
            "DELETE FROM midi_cc_maps WHERE plugin_name = ?", (plugin_name,)
        )
        self._conn.commit()
        return cursor.rowcount

    def close(self) -> None:
        """Close the database connection."""
        self._conn.close()

    def __del__(self) -> None:
        """Close on garbage collection."""
        try:
            self._conn.close()
        except Exception:
            pass
