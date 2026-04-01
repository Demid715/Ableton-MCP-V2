"""MIDI Bridge MCP Server — FastMCP tools for MIDI CC control via loopMIDI.

Tools for sending CC, Program Change, Bank Select, CC sweep, and CC mapping CRUD.
"""

from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

from src.midi_bridge.cc_map_store import CCMapStore
from src.midi_bridge.cc_sender import (
    midi_bank_select as _bank_select,
)
from src.midi_bridge.cc_sender import (
    midi_cc_send as _cc_send,
)
from src.midi_bridge.cc_sender import (
    midi_cc_sweep as _cc_sweep,
)
from src.midi_bridge.cc_sender import (
    midi_program_change as _pc,
)
from src.midi_bridge.port_manager import MidiPortManager
from src.shared.logger import get_logger

logger = get_logger(__name__)

mcp = FastMCP("MIDI Bridge")

# Shared singleton instances
_port_manager = MidiPortManager()
_cc_store = CCMapStore(db_path=Path("data/plugin_db.sqlite"))


def _safe(fn: Any, *args: Any, **kwargs: Any) -> Any:
    """Wrap MIDI operations with error handling."""
    try:
        return fn(*args, **kwargs)
    except Exception as e:
        logger.error("MIDI tool error: %s", e)
        return {"error": str(e)}


def _ensure_connected() -> None:
    """Auto-connect to first available port if not connected."""
    if not _port_manager.is_connected:
        ports = _port_manager.list_ports()
        if not ports:
            raise RuntimeError("No MIDI ports available. Is loopMIDI running?")
        # Try AbletonMCP first, then first available
        for p in ports:
            if "abletonmcp" in p["name"].lower():
                _port_manager.connect(p["name"])
                return
        _port_manager.connect_by_index(0)


# ===========================================================================
# MIDI Send tools
# ===========================================================================


@mcp.tool()
def midi_cc_send(channel: int, cc: int, value: int) -> Any:
    """Send a MIDI Control Change message.

    Args:
        channel: MIDI channel (0-15).
        cc: CC number (0-127).
        value: CC value (0-127).
    """
    def _do() -> dict[str, Any]:
        _ensure_connected()
        _cc_send(_port_manager, channel, cc, value)
        return {"status": "ok", "channel": channel, "cc": cc, "value": value}

    return _safe(_do)


@mcp.tool()
def midi_program_change(channel: int, program: int) -> Any:
    """Send a MIDI Program Change message.

    Args:
        channel: MIDI channel (0-15).
        program: Program number (0-127).
    """
    def _do() -> dict[str, Any]:
        _ensure_connected()
        _pc(_port_manager, channel, program)
        return {"status": "ok", "channel": channel, "program": program}

    return _safe(_do)


@mcp.tool()
def midi_bank_select(channel: int, msb: int, lsb: int, program: int) -> Any:
    """Send Bank Select (CC0 + CC32) followed by Program Change.

    Args:
        channel: MIDI channel (0-15).
        msb: Bank Select MSB (0-127).
        lsb: Bank Select LSB (0-127).
        program: Program number (0-127).
    """
    def _do() -> dict[str, Any]:
        _ensure_connected()
        _bank_select(_port_manager, channel, msb, lsb, program)
        return {"status": "ok", "channel": channel, "msb": msb, "lsb": lsb, "program": program}

    return _safe(_do)


@mcp.tool()
def midi_cc_sweep(
    channel: int, cc: int, start: int, end: int,
    duration_ms: int, steps: int = 32,
) -> Any:
    """Smoothly sweep a CC value from start to end.

    Args:
        channel: MIDI channel (0-15).
        cc: CC number (0-127).
        start: Starting value (0-127).
        end: Ending value (0-127).
        duration_ms: Total duration in milliseconds.
        steps: Number of steps (default 32).
    """
    def _do() -> dict[str, Any]:
        _ensure_connected()
        _cc_sweep(_port_manager, channel, cc, start, end, duration_ms, steps)
        return {"status": "ok", "cc": cc, "start": start, "end": end, "steps": steps}

    return _safe(_do)


# ===========================================================================
# CC Mapping CRUD tools
# ===========================================================================


@mcp.tool()
def midi_cc_map_create(
    plugin_name: str, param_name: str, cc_number: int,
    channel: int = 0, min_value: float = 0.0, max_value: float = 1.0,
    description: str = "",
) -> Any:
    """Create a CC → parameter mapping (persistent in SQLite).

    Args:
        plugin_name: VST plugin name.
        param_name: Parameter name.
        cc_number: MIDI CC number (0-127).
        channel: MIDI channel (0-15).
        min_value: Min parameter value (0.0-1.0).
        max_value: Max parameter value (0.0-1.0).
        description: Optional description.
    """
    def _do() -> dict[str, Any]:
        map_id = _cc_store.create(
            plugin_name, param_name, cc_number,
            channel, min_value, max_value, description,
        )
        return {"status": "ok", "id": map_id}

    return _safe(_do)


@mcp.tool()
def midi_cc_map_list(plugin_name: str = "") -> Any:
    """List CC mappings, optionally filtered by plugin.

    Args:
        plugin_name: Filter by plugin (empty = all).
    """
    def _do() -> list[dict[str, Any]]:
        return _cc_store.list_all(plugin_name=plugin_name or None)

    return _safe(_do)
