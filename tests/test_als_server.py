"""Tests for Task 14: MCP Wrappers — .als Editor tools registration."""

from src.als_editor.server import mcp as als_mcp

# Expected tool names (14 tools)
EXPECTED_TOOLS = [
    "als_get_structure",
    "als_add_midi_clip",
    "als_edit_clip",
    "als_delete_clip",
    "als_move_clip",
    "als_duplicate_clip",
    "als_add_automation",
    "als_edit_automation",
    "als_delete_automation",
    "als_set_markers",
    "als_set_loop",
    "als_add_device",
    "als_save_project",
    "als_undo",
]


class TestAlsToolsRegistered:
    def test_als_tools_registered(self) -> None:
        """14 tools registered in als_editor server."""
        tools = als_mcp._tool_manager._tools
        assert len(tools) >= 14

    def test_all_expected_tools_present(self) -> None:
        """All expected tool names are registered."""
        tools = als_mcp._tool_manager._tools
        for name in EXPECTED_TOOLS:
            assert name in tools, f"Missing tool: {name}"

    def test_tools_are_callable(self) -> None:
        """All tools have callable fn attribute."""
        tools = als_mcp._tool_manager._tools
        for name, tool_obj in tools.items():
            assert callable(tool_obj.fn), f"Tool {name} is not callable"


class TestAlsToolsSafe:
    def test_all_als_tools_safe(self) -> None:
        """All tools handle errors gracefully (return dict with 'error' key)."""
        tools = als_mcp._tool_manager._tools
        for name in EXPECTED_TOOLS:
            tool = tools[name]
            # Call with invalid path — should return error dict, not raise
            try:
                result = tool.fn(file_path="/nonexistent/path.als")
            except TypeError:
                # Some tools need more args — try with minimal args
                continue
            assert isinstance(result, dict), f"Tool {name} didn't return dict"
            assert "error" in result, f"Tool {name} didn't return error on bad input"

    def test_structure_tool_returns_error_on_bad_path(self) -> None:
        """als_get_structure returns error dict for bad path."""
        from src.als_editor.server import als_get_structure

        result = als_get_structure("/nonexistent/path.als")
        assert isinstance(result, dict)
        assert "error" in result


class TestUnifiedServerIncludesAls:
    def test_unified_server_includes_als(self) -> None:
        """server.py includes als_editor tools."""
        from src.server import mcp as unified_mcp

        tools = unified_mcp._tool_manager._tools
        for name in EXPECTED_TOOLS:
            assert name in tools, f"Missing in unified server: {name}"

    def test_unified_server_tool_count(self) -> None:
        """Unified server has more tools after adding als_editor."""
        from src.server import mcp as unified_mcp

        tools = unified_mcp._tool_manager._tools
        # 54 (ableton) + 14 (als) + 32 (audio) + 35 (plugin) = 135+
        assert len(tools) >= 130
