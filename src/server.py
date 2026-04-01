"""Ableton MCP — Unified facade server.

Single MCP endpoint combining:
  - Ableton Control (transport, tracks, clips, mixer, MIDI generator, browser) — 61 tools
  - ALS Editor (structure, clips, automation, markers, workflow) — 14 tools
  - Audio Analysis (capture, spectrum, loudness, pitch, rhythm, quality) — 32 tools
  - MIDI Bridge (CC send, sweep, bank select, map CRUD) — 6 tools
  - Plugin Intelligence (catalog, presets, templates, recommender, KB) — 35 tools
  - Sound Catalog (search, indexing, analysis, description) — 18 tools
  - Preset Loader (search+load, resolve, CC param control) — 11 tools

Sub-servers remain independently runnable via their own server.py files.
"""

from mcp.server.fastmcp import FastMCP

from src.shared.logger import get_logger

logger = get_logger(__name__)

mcp = FastMCP("Ableton MCP")


def _collect_tools() -> int:
    """Import sub-servers and aggregate all their tools into the unified server."""
    from src.ableton_control.server import mcp as ableton_mcp
    from src.als_editor.server import mcp as als_mcp
    from src.audio_analysis.server import mcp as audio_mcp
    from src.midi_bridge.server import mcp as midi_mcp
    from src.plugin_intelligence.server import mcp as plugin_mcp
    from src.preset_loader.server import mcp as preset_mcp
    from src.sound_catalog.server import mcp as catalog_mcp

    sub_servers = [
        ("ableton_control", ableton_mcp),
        ("als_editor", als_mcp),
        ("audio_analysis", audio_mcp),
        ("midi_bridge", midi_mcp),
        ("plugin_intelligence", plugin_mcp),
        ("preset_loader", preset_mcp),
        ("sound_catalog", catalog_mcp),
    ]

    total = 0
    for module_name, sub_mcp in sub_servers:
        tools = sub_mcp._tool_manager._tools
        for tool_name, tool_obj in tools.items():
            mcp._tool_manager._tools[tool_name] = tool_obj
        count = len(tools)
        total += count
        logger.info("Loaded %d tools from %s", count, module_name)

    return total


_total = _collect_tools()
logger.info("Ableton MCP unified server ready — %d tools", _total)


if __name__ == "__main__":
    mcp.run(transport="stdio")
