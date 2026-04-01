"""Tests for Task 18: MCP Wrappers — MIDI Bridge tools registration."""

from src.midi_bridge.server import mcp as midi_mcp

EXPECTED_TOOLS = [
    "midi_cc_send",
    "midi_program_change",
    "midi_bank_select",
    "midi_cc_sweep",
    "midi_cc_map_create",
    "midi_cc_map_list",
]


class TestMidiToolsRegistered:
    def test_midi_tools_registered(self) -> None:
        """6 tools registered."""
        tools = midi_mcp._tool_manager._tools
        assert len(tools) >= 6

    def test_all_expected_tools_present(self) -> None:
        """All expected tool names present."""
        tools = midi_mcp._tool_manager._tools
        for name in EXPECTED_TOOLS:
            assert name in tools, f"Missing tool: {name}"

    def test_tools_callable(self) -> None:
        """All tools have callable fn."""
        tools = midi_mcp._tool_manager._tools
        for name, tool_obj in tools.items():
            assert callable(tool_obj.fn), f"{name} not callable"


class TestUnifiedServerIncludesMidi:
    def test_unified_server_includes_midi(self) -> None:
        """server.py includes MIDI bridge tools."""
        from src.server import mcp as unified_mcp

        tools = unified_mcp._tool_manager._tools
        for name in EXPECTED_TOOLS:
            assert name in tools, f"Missing in unified: {name}"

    def test_unified_total_count(self) -> None:
        """Total tool count increased."""
        from src.server import mcp as unified_mcp

        tools = unified_mcp._tool_manager._tools
        # 54 + 14 + 32 + 6 + 35 = 141+
        assert len(tools) >= 135
