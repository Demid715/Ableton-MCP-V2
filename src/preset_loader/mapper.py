"""Preset Mapper — resolve preset names to MIDI CC0+PC coordinates.

Loads JSON preset maps from data/ directory. Each map defines:
- plugin name
- folder→CC0 mapping
- preset→PC mapping within each folder

Supports fuzzy matching (contains, case-insensitive) for preset names.
"""

import json
from pathlib import Path
from typing import Any

from src.shared.logger import get_logger

logger = get_logger(__name__)

DEFAULT_MAP_DIR = Path("data")


class PresetMapper:
    """Maps preset names to MIDI CC0+PC for a specific plugin."""

    def __init__(self, map_path: Path | None = None) -> None:
        self._maps: dict[str, dict[str, Any]] = {}
        self._reverse: dict[str, dict[str, dict[str, Any]]] = {}
        if map_path:
            self.load_map(map_path)

    def load_map(self, path: Path) -> str:
        """Load a preset map JSON file.

        Returns:
            Plugin name from the map.
        """
        with open(path, encoding="utf-8") as f:
            data = json.load(f)

        plugin: str = data["plugin"]
        self._maps[plugin.lower()] = data

        # Build reverse lookup: preset_name_lower → {cc0, pc, folder, full_name}
        reverse: dict[str, dict[str, Any]] = {}
        for folder_name, folder_info in data["folders"].items():
            cc0 = folder_info["cc0"]
            folder = folder_info.get("folder", folder_name)
            for pc_str, name in folder_info["presets"].items():
                key = name.lower()
                reverse[key] = {
                    "cc0": cc0,
                    "pc": int(pc_str),
                    "folder": folder,
                    "full_name": name,
                }

        self._reverse[plugin.lower()] = reverse
        logger.info(
            "Loaded preset map: %s (%d presets)",
            plugin,
            len(reverse),
        )
        return plugin

    def load_all_maps(self, map_dir: Path | None = None) -> list[str]:
        """Load all *_preset_map.json files from directory.

        Returns:
            List of loaded plugin names.
        """
        directory = map_dir or DEFAULT_MAP_DIR
        loaded: list[str] = []
        for path in sorted(directory.glob("*_preset_map.json")):
            try:
                plugin = self.load_map(path)
                loaded.append(plugin)
            except Exception as e:
                logger.warning("Failed to load %s: %s", path.name, e)
        return loaded

    def resolve(
        self,
        plugin: str,
        preset_name: str,
    ) -> dict[str, Any] | None:
        """Resolve preset name to CC0+PC coordinates.

        Tries exact match first, then contains match.

        Args:
            plugin: Plugin name (e.g. "Serum").
            preset_name: Preset name (full or partial).

        Returns:
            Dict with cc0, pc, folder, full_name or None if not found.
        """
        reverse = self._reverse.get(plugin.lower())
        if not reverse:
            return None

        name_lower = preset_name.lower()

        # Exact match
        if name_lower in reverse:
            return reverse[name_lower]

        # Contains match — find best (shortest name that contains query)
        candidates: list[tuple[str, dict[str, Any]]] = []
        for key, info in reverse.items():
            if name_lower in key:
                candidates.append((key, info))

        if not candidates:
            return None

        # Return shortest match (most specific)
        candidates.sort(key=lambda x: len(x[0]))
        return candidates[0][1]

    def list_folders(self, plugin: str) -> list[dict[str, Any]] | None:
        """List all folders/banks for a plugin.

        Returns:
            List of {folder, cc0, count} or None if plugin not loaded.
        """
        data = self._maps.get(plugin.lower())
        if not data:
            return None

        result: list[dict[str, Any]] = []
        for folder_name, folder_info in data["folders"].items():
            result.append({
                "folder": folder_info.get("folder", folder_name),
                "cc0": folder_info["cc0"],
                "count": folder_info["count"],
            })
        result.sort(key=lambda x: x["cc0"])
        return result

    def list_presets_in_folder(
        self,
        plugin: str,
        folder: str,
    ) -> list[dict[str, Any]] | None:
        """List all presets in a specific folder.

        Returns:
            List of {name, pc} or None.
        """
        data = self._maps.get(plugin.lower())
        if not data:
            return None

        for folder_name, folder_info in data["folders"].items():
            actual_name = folder_info.get("folder", folder_name)
            if actual_name.lower() == folder.lower():
                return [
                    {"name": name, "pc": int(pc)}
                    for pc, name in sorted(
                        folder_info["presets"].items(),
                        key=lambda x: int(x[0]),
                    )
                ]
        return None

    @property
    def loaded_plugins(self) -> list[str]:
        """List of plugins with loaded maps."""
        return [
            data["plugin"]
            for data in self._maps.values()
        ]
