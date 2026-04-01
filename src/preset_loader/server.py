"""Preset Loader MCP Server — autonomous VST preset switching + parameter control.

Tools for searching presets in ChromaDB, loading them via MIDI CC0+PC,
and controlling plugin parameters via MIDI CC.
"""

from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

from src.midi_bridge.port_manager import MidiPortManager
from src.preset_loader.loader import (
    CCParamMap,
    load_preset_by_coordinates,
    load_preset_by_name,
    search_and_load_preset,
    set_param,
    sweep_param,
)
from src.preset_loader.mapper import PresetMapper
from src.shared.logger import get_logger

logger = get_logger(__name__)

mcp = FastMCP("Preset Loader")

# Shared instances
_port_manager = MidiPortManager()
_mapper = PresetMapper()
_cc_map = CCParamMap()

# Auto-load all preset maps and CC maps on import
_loaded = _mapper.load_all_maps(Path("data"))
if _loaded:
    logger.info("Preset maps loaded: %s", ", ".join(_loaded))

_cc_loaded = _cc_map.load_all_maps(Path("data"))
if _cc_loaded:
    logger.info("CC maps loaded: %s", ", ".join(_cc_loaded))


def _safe(fn: Any, *args: Any, **kwargs: Any) -> Any:
    """Wrap operations with error handling."""
    try:
        return fn(*args, **kwargs)
    except Exception as e:
        logger.error("Preset loader error: %s", e)
        return {"error": str(e)}


def _ensure_connected() -> None:
    """Auto-connect to AbletonMCP MIDI port."""
    if not _port_manager.is_connected:
        ports = _port_manager.list_ports()
        if not ports:
            raise RuntimeError("No MIDI ports available. Is loopMIDI running?")
        for p in ports:
            if "abletonmcp" in p["name"].lower():
                _port_manager.connect(p["name"])
                return
        _port_manager.connect_by_index(0)


# ===========================================================================
# Preset Loading tools
# ===========================================================================


@mcp.tool()
def preset_load_by_name(
    plugin: str,
    preset_name: str,
    channel: int = 0,
) -> Any:
    """Load a VST preset by name via MIDI CC0+PC.

    Looks up the preset in the preset map and sends the
    corresponding CC0 (bank/folder) + Program Change.

    Args:
        plugin: Plugin name (e.g. "Serum").
        preset_name: Full or partial preset name.
        channel: MIDI channel (0-15, default 0).
    """
    def _do() -> dict[str, Any]:
        _ensure_connected()
        return load_preset_by_name(
            _port_manager, _mapper, plugin, preset_name, channel,
        )

    return _safe(_do)


@mcp.tool()
def preset_load_by_coordinates(
    cc0: int,
    pc: int,
    channel: int = 0,
) -> Any:
    """Load a VST preset by raw CC0 (bank) + PC (program) coordinates.

    Sends CC0 followed by Program Change. Use when you know
    the exact bank/program numbers.

    Args:
        cc0: Bank/folder number (1-127).
        pc: Program number (0-127).
        channel: MIDI channel (0-15, default 0).
    """
    def _do() -> dict[str, Any]:
        _ensure_connected()
        return load_preset_by_coordinates(
            _port_manager, cc0, pc, channel,
        )

    return _safe(_do)


@mcp.tool()
def preset_search_and_load(
    query: str,
    plugin: str,
    category: str | None = None,
    genre: str | None = None,
    channel: int = 0,
    n_results: int = 5,
) -> Any:
    """Search for a preset by description and load it via MIDI.

    Full autonomous pipeline:
    1. Search ChromaDB Sound Catalog by natural language query
    2. Find the best matching preset that exists in the preset map
    3. Send CC0+PC via MIDI to switch to that preset

    Args:
        query: Natural language description (EN/RU). E.g. "dark aggressive bass".
        plugin: Target plugin name (e.g. "Serum").
        category: Optional category filter (bass, pad, lead, synth, fx, etc.).
        genre: Optional genre context (dark_rnb, trap, pop, etc.).
        channel: MIDI channel (0-15, default 0).
        n_results: Number of search results to check (default 5).
    """
    def _do() -> dict[str, Any]:
        _ensure_connected()
        return search_and_load_preset(
            _port_manager, _mapper, query, plugin,
            category=category, genre=genre, channel=channel,
            n_results=n_results,
        )

    return _safe(_do)


@mcp.tool()
def preset_list_folders(plugin: str) -> Any:
    """List all preset folders/banks for a plugin.

    Shows CC0 values and preset counts per folder.

    Args:
        plugin: Plugin name (e.g. "Serum").
    """
    def _do() -> Any:
        folders = _mapper.list_folders(plugin)
        if folders is None:
            return {"error": f"No preset map loaded for '{plugin}'"}
        return {"plugin": plugin, "folders": folders}

    return _safe(_do)


@mcp.tool()
def preset_list_in_folder(plugin: str, folder: str) -> Any:
    """List all presets in a specific folder with their PC numbers.

    Args:
        plugin: Plugin name (e.g. "Serum").
        folder: Folder name (e.g. "Bass", "Pads", "Leads").
    """
    def _do() -> Any:
        presets = _mapper.list_presets_in_folder(plugin, folder)
        if presets is None:
            return {"error": f"Folder '{folder}' not found for '{plugin}'"}
        return {"plugin": plugin, "folder": folder, "presets": presets}

    return _safe(_do)


@mcp.tool()
def preset_resolve(plugin: str, preset_name: str) -> Any:
    """Resolve a preset name to CC0+PC coordinates without sending MIDI.

    Useful for checking if a preset is in the map before loading.

    Args:
        plugin: Plugin name (e.g. "Serum").
        preset_name: Full or partial preset name.
    """
    def _do() -> dict[str, Any]:
        resolved = _mapper.resolve(plugin, preset_name)
        if not resolved:
            return {"error": f"Preset '{preset_name}' not found in {plugin} map"}
        return {"plugin": plugin, **resolved}

    return _safe(_do)


@mcp.tool()
def preset_loaded_plugins() -> Any:
    """List all plugins with loaded preset maps."""
    return {"plugins": _mapper.loaded_plugins}


# ===========================================================================
# CC Parameter Control tools
# ===========================================================================


@mcp.tool()
def preset_set_param(
    plugin: str,
    param_name: str,
    value: int,
    channel: int = 0,
) -> Any:
    """Set a plugin parameter by name via MIDI CC.

    Uses the CC parameter map to resolve parameter names to CC numbers.
    Supports partial matching (e.g. "Cutoff" matches "Filter_Cutoff").

    Args:
        plugin: Plugin name (e.g. "Serum").
        param_name: Parameter name (full or partial, e.g. "Filter_Cutoff" or "Cutoff").
        value: MIDI value (0-127).
        channel: MIDI channel (0-15, default 0).
    """
    def _do() -> dict[str, Any]:
        _ensure_connected()
        return set_param(_port_manager, _cc_map, plugin, param_name, value, channel)

    return _safe(_do)


@mcp.tool()
def preset_sweep_param(
    plugin: str,
    param_name: str,
    start: int = 0,
    end: int = 127,
    steps: int = 32,
    duration_ms: int = 1000,
    channel: int = 0,
) -> Any:
    """Smoothly sweep a plugin parameter from start to end value.

    Great for filter sweeps, reverb builds, LFO rate changes, etc.

    Args:
        plugin: Plugin name (e.g. "Serum").
        param_name: Parameter name (full or partial).
        start: Start value (0-127, default 0).
        end: End value (0-127, default 127).
        steps: Number of steps (default 32).
        duration_ms: Duration in milliseconds (default 1000).
        channel: MIDI channel (0-15, default 0).
    """
    def _do() -> dict[str, Any]:
        _ensure_connected()
        return sweep_param(
            _port_manager, _cc_map, plugin, param_name,
            start=start, end=end, steps=steps,
            duration_ms=duration_ms, channel=channel,
        )

    return _safe(_do)


@mcp.tool()
def preset_list_params(plugin: str) -> Any:
    """List all CC-mapped parameters for a plugin.

    Shows parameter names, assigned CC numbers, and .mmp positions.

    Args:
        plugin: Plugin name (e.g. "Serum").
    """
    def _do() -> Any:
        params = _cc_map.list_params(plugin)
        if params is None:
            return {"error": f"No CC map loaded for '{plugin}'"}
        return {"plugin": plugin, "total": len(params), "params": params}

    return _safe(_do)


@mcp.tool()
def preset_resolve_param(plugin: str, param_name: str) -> Any:
    """Resolve a parameter name to its CC number without sending MIDI.

    Useful for checking what CC controls a parameter.

    Args:
        plugin: Plugin name (e.g. "Serum").
        param_name: Full or partial parameter name.
    """
    def _do() -> dict[str, Any]:
        resolved = _cc_map.resolve_param(plugin, param_name)
        if not resolved:
            return {"error": f"Parameter '{param_name}' not found in {plugin} CC map"}
        return {"plugin": plugin, **resolved}

    return _safe(_do)
