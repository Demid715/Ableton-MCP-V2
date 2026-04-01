"""Preset Loader — full pipeline: ChromaDB search → MIDI CC0+PC → preset switch.

Connects Sound Catalog semantic search with MIDI preset switching.
Workflow: search_sound("dark bass") → find in preset map → send CC0+PC.
Also provides CC parameter control for loaded plugins.
"""

import json
import time
from pathlib import Path
from typing import Any

from src.midi_bridge.cc_sender import midi_cc_send, midi_program_change
from src.midi_bridge.port_manager import MidiPortManager
from src.preset_loader.mapper import PresetMapper
from src.shared.logger import get_logger
from src.sound_catalog.search import search_sound

logger = get_logger(__name__)

DEFAULT_CC_MAP_DIR = Path("data")

# Delay between CC0 and PC messages (seconds)
CC0_PC_DELAY = 0.1


def load_preset_by_coordinates(
    port: MidiPortManager,
    cc0: int,
    pc: int,
    channel: int = 0,
) -> dict[str, Any]:
    """Send CC0+PC to switch preset on connected plugin.

    Args:
        port: Connected MidiPortManager.
        cc0: Bank/folder number (1-127, 0 is ignored by most VSTs).
        pc: Program number within bank (0-127).
        channel: MIDI channel (0-15).

    Returns:
        Status dict with sent values.
    """
    midi_cc_send(port, channel, 0, cc0)
    time.sleep(CC0_PC_DELAY)
    midi_program_change(port, channel, pc)
    logger.info("Preset switch: CC0=%d PC=%d ch=%d", cc0, pc, channel)
    return {"status": "ok", "cc0": cc0, "pc": pc, "channel": channel}


def load_preset_by_name(
    port: MidiPortManager,
    mapper: PresetMapper,
    plugin: str,
    preset_name: str,
    channel: int = 0,
) -> dict[str, Any]:
    """Load a preset by name using the preset map.

    Args:
        port: Connected MidiPortManager.
        mapper: PresetMapper with loaded maps.
        plugin: Plugin name (e.g. "Serum").
        preset_name: Full or partial preset name.
        channel: MIDI channel.

    Returns:
        Status dict with resolved preset info.
    """
    resolved = mapper.resolve(plugin, preset_name)
    if not resolved:
        return {
            "error": f"Preset '{preset_name}' not found in {plugin} map",
            "hint": "Check preset name or load the preset map",
        }

    result = load_preset_by_coordinates(
        port, resolved["cc0"], resolved["pc"], channel,
    )
    result["preset"] = resolved["full_name"]
    result["folder"] = resolved["folder"]
    return result


def search_and_load_preset(
    port: MidiPortManager,
    mapper: PresetMapper,
    query: str,
    plugin: str,
    category: str | None = None,
    genre: str | None = None,
    channel: int = 0,
    n_results: int = 5,
) -> dict[str, Any]:
    """Full pipeline: search ChromaDB → resolve to CC0+PC → switch preset.

    Searches Sound Catalog for matching presets, finds the best one
    that exists in the preset map, and sends MIDI to switch to it.

    Args:
        port: Connected MidiPortManager.
        mapper: PresetMapper with loaded maps.
        query: Natural language search query.
        plugin: Target plugin name.
        category: Optional category filter (bass, pad, lead, etc.).
        genre: Optional genre context.
        channel: MIDI channel.
        n_results: Number of search results to check.

    Returns:
        Status dict with search results and loaded preset info.
    """
    # Step 1: Search ChromaDB
    results = search_sound(
        query,
        plugin=plugin,
        category=category,
        genre=genre,
        n_results=n_results,
    )

    if not results:
        return {
            "error": "No presets found in Sound Catalog",
            "query": query,
            "plugin": plugin,
        }

    # Step 2: Find first result that has a preset map entry
    for r in results:
        preset_name = r.get("name", "")
        if not preset_name:
            continue

        resolved = mapper.resolve(plugin, preset_name)
        if resolved:
            # Step 3: Send MIDI
            load_preset_by_coordinates(
                port, resolved["cc0"], resolved["pc"], channel,
            )
            return {
                "status": "ok",
                "loaded_preset": resolved["full_name"],
                "folder": resolved["folder"],
                "cc0": resolved["cc0"],
                "pc": resolved["pc"],
                "search_query": query,
                "search_score": r.get("score", 0.0),
                "all_results": [
                    {"name": x.get("name", ""), "score": x.get("score", 0.0)}
                    for x in results[:5]
                ],
            }

    # No mappable preset found
    return {
        "error": "Found presets in catalog but none matched the preset map",
        "query": query,
        "plugin": plugin,
        "search_results": [
            {"name": r.get("name", ""), "plugin": r.get("plugin", "")}
            for r in results[:5]
        ],
        "hint": "The preset names in ChromaDB may differ from .fxp filenames",
    }


# ===========================================================================
# CC Parameter Control
# ===========================================================================


class CCParamMap:
    """Loads CC parameter maps for plugins (e.g. serum_cc_map.json)."""

    def __init__(self) -> None:
        self._maps: dict[str, dict[str, Any]] = {}

    def load_map(self, path: Path) -> str:
        """Load a CC map JSON file. Returns plugin name."""
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        plugin: str = data["plugin"]
        self._maps[plugin.lower()] = data
        logger.info(
            "Loaded CC map: %s (%d params)",
            plugin,
            len(data.get("params", {})),
        )
        return plugin

    def load_all_maps(self, map_dir: Path | None = None) -> list[str]:
        """Load all *_cc_map.json files from directory."""
        directory = map_dir or DEFAULT_CC_MAP_DIR
        loaded: list[str] = []
        for path in sorted(directory.glob("*_cc_map.json")):
            try:
                plugin = self.load_map(path)
                loaded.append(plugin)
            except Exception as e:
                logger.warning("Failed to load CC map %s: %s", path.name, e)
        return loaded

    def resolve_param(
        self, plugin: str, param_name: str,
    ) -> dict[str, Any] | None:
        """Resolve parameter name to CC number.

        Tries exact match first, then case-insensitive contains match.
        """
        data = self._maps.get(plugin.lower())
        if not data:
            return None

        params = data.get("params", {})
        name_lower = param_name.lower()

        # Exact match (case-insensitive on key)
        for key, info in params.items():
            if key.lower() == name_lower:
                return {"param": key, **info}

        # Contains match
        candidates: list[tuple[str, dict[str, Any]]] = []
        for key, info in params.items():
            if name_lower in key.lower():
                candidates.append((key, info))

        if not candidates:
            return None

        candidates.sort(key=lambda x: len(x[0]))
        return {"param": candidates[0][0], **candidates[0][1]}

    def list_params(self, plugin: str) -> list[dict[str, Any]] | None:
        """List all CC-mapped parameters for a plugin."""
        data = self._maps.get(plugin.lower())
        if not data:
            return None
        return [
            {"param": key, "cc": info["cc"], "position": info["position"]}
            for key, info in data.get("params", {}).items()
        ]

    @property
    def loaded_plugins(self) -> list[str]:
        """List of plugins with loaded CC maps."""
        return [d["plugin"] for d in self._maps.values()]


def set_param(
    port: MidiPortManager,
    cc_map: CCParamMap,
    plugin: str,
    param_name: str,
    value: int,
    channel: int = 0,
) -> dict[str, Any]:
    """Set a plugin parameter by name via MIDI CC.

    Args:
        port: Connected MidiPortManager.
        cc_map: CCParamMap with loaded maps.
        plugin: Plugin name (e.g. "Serum").
        param_name: Parameter name (full or partial, e.g. "Filter_Cutoff").
        value: MIDI value (0-127).
        channel: MIDI channel (0-15).
    """
    resolved = cc_map.resolve_param(plugin, param_name)
    if not resolved:
        return {
            "error": f"Parameter '{param_name}' not found in {plugin} CC map",
            "hint": "Use preset_list_params to see available parameters",
        }

    cc = resolved["cc"]
    midi_cc_send(port, channel, cc, value)
    logger.info(
        "Set %s.%s = %d (CC%d ch%d)",
        plugin, resolved["param"], value, cc, channel,
    )
    return {
        "status": "ok",
        "plugin": plugin,
        "param": resolved["param"],
        "cc": cc,
        "value": value,
        "channel": channel,
    }


def sweep_param(
    port: MidiPortManager,
    cc_map: CCParamMap,
    plugin: str,
    param_name: str,
    start: int = 0,
    end: int = 127,
    steps: int = 32,
    duration_ms: int = 1000,
    channel: int = 0,
) -> dict[str, Any]:
    """Smoothly sweep a plugin parameter from start to end.

    Args:
        port: Connected MidiPortManager.
        cc_map: CCParamMap with loaded maps.
        plugin: Plugin name.
        param_name: Parameter name (full or partial).
        start: Start value (0-127).
        end: End value (0-127).
        steps: Number of steps.
        duration_ms: Duration in milliseconds.
        channel: MIDI channel (0-15).
    """
    resolved = cc_map.resolve_param(plugin, param_name)
    if not resolved:
        return {
            "error": f"Parameter '{param_name}' not found in {plugin} CC map",
        }

    cc = resolved["cc"]
    delay = duration_ms / 1000.0 / steps

    for i in range(steps + 1):
        val = int(start + (end - start) * i / steps)
        val = max(0, min(127, val))
        midi_cc_send(port, channel, cc, val)
        if i < steps:
            time.sleep(delay)

    logger.info(
        "Sweep %s.%s: %d->%d (%d steps, %dms)",
        plugin, resolved["param"], start, end, steps, duration_ms,
    )
    return {
        "status": "ok",
        "plugin": plugin,
        "param": resolved["param"],
        "cc": cc,
        "start": start,
        "end": end,
        "steps": steps,
        "duration_ms": duration_ms,
    }
