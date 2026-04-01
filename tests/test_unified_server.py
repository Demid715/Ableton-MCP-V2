"""Tests for Unified MCP Server — all tools under one roof."""

from unittest.mock import AsyncMock, MagicMock, patch

# Patch external dependencies before importing unified server
with patch("src.ableton_control.server.AbletonOSCClient") as MockOSC, \
     patch("src.ableton_control.server.load_config") as MockAbletonConfig, \
     patch("src.plugin_intelligence.server.load_config") as MockPluginConfig:
    mock_osc = MagicMock()
    mock_osc.send = MagicMock()
    mock_osc.query = AsyncMock()
    MockOSC.return_value = mock_osc

    mock_cfg = MagicMock()
    mock_cfg.osc = MagicMock()
    MockAbletonConfig.return_value = mock_cfg

    plugin_cfg = MagicMock()
    plugin_cfg.plugins = MagicMock()
    plugin_cfg.plugins.db_path = ":memory:"
    plugin_cfg.plugins.vst2_paths = []
    plugin_cfg.plugins.vst3_path = ""
    plugin_cfg.plugins.ableton_user_library = ""
    MockPluginConfig.return_value = plugin_cfg

    from src.server import mcp


def _tool_names() -> set[str]:
    return set(mcp._tool_manager._tools.keys())


class TestUnifiedToolCount:
    def test_total_tools_at_least_111(self):
        assert len(mcp._tool_manager._tools) >= 111

    def test_server_name(self):
        assert mcp.name == "Ableton MCP"


class TestAbletonControlTools:
    def test_transport_tools(self):
        expected = {"transport_play", "transport_stop", "transport_record",
                    "set_tempo", "get_transport_state"}
        assert expected.issubset(_tool_names())

    def test_track_tools(self):
        expected = {"list_tracks", "create_midi_track", "create_audio_track",
                    "delete_track", "rename_track"}
        assert expected.issubset(_tool_names())

    def test_clip_tools(self):
        expected = {"create_midi_clip", "add_notes_to_clip"}
        assert expected.issubset(_tool_names())

    def test_mixer_tools(self):
        expected = {"set_track_volume", "set_track_pan", "get_mixer_state"}
        assert expected.issubset(_tool_names())

    def test_midi_generator_tools(self):
        expected = {"generate_drums", "generate_melody_line", "generate_chords",
                    "generate_bass"}
        assert expected.issubset(_tool_names())


class TestAudioAnalysisTools:
    def test_capture_tool(self):
        assert "capture_audio" in _tool_names()

    def test_spectrum_tools(self):
        names = _tool_names()
        assert any("spectrum" in n for n in names)

    def test_loudness_tools(self):
        names = _tool_names()
        assert any("loudness" in n for n in names)

    def test_pitch_tools(self):
        names = _tool_names()
        assert any("key" in n or "pitch" in n for n in names)

    def test_rhythm_tools(self):
        names = _tool_names()
        assert any("tempo" in n or "rhythm" in n for n in names)


class TestPluginIntelligenceTools:
    def test_scanner_tools(self):
        expected = {"scan_all_plugins"}
        assert expected.issubset(_tool_names())

    def test_catalog_tools(self):
        names = _tool_names()
        assert any("plugin" in n for n in names)

    def test_template_tools(self):
        names = _tool_names()
        assert any("template" in n or "genre" in n for n in names)

    def test_recommender_tools(self):
        names = _tool_names()
        assert any("chain" in n or "recommend" in n for n in names)


# ===========================================================================
# Task 6: Browser, Configure, Automation tools registered & _safe() wrapped
# ===========================================================================


class TestBrowserToolsRegistered:
    """Verify all Browser API tools from Tasks 2-3 are in the server registry."""

    def test_browser_list_plugins(self):
        assert "browser_list_plugins" in _tool_names()

    def test_browser_list_instruments(self):
        assert "browser_list_instruments" in _tool_names()

    def test_browser_list_audio_effects(self):
        assert "browser_list_audio_effects" in _tool_names()

    def test_browser_list_midi_effects(self):
        assert "browser_list_midi_effects" in _tool_names()

    def test_browser_search(self):
        assert "browser_search" in _tool_names()

    def test_browser_load_plugin(self):
        assert "browser_load_plugin" in _tool_names()

    def test_browser_plugins_count(self):
        assert "browser_plugins_count" in _tool_names()

    def test_all_browser_tools_present(self):
        expected = {
            "browser_list_plugins",
            "browser_list_instruments",
            "browser_list_audio_effects",
            "browser_list_midi_effects",
            "browser_search",
            "browser_load_plugin",
            "browser_plugins_count",
        }
        assert expected.issubset(_tool_names()), (
            f"Missing browser tools: {expected - _tool_names()}"
        )


class TestConfigureToolsRegistered:
    """Verify Configure mode tools from Task 4 are in the server registry."""

    def test_get_device_parameters_full(self):
        assert "get_device_parameters_full" in _tool_names()

    def test_get_device_configure_list(self):
        assert "get_device_configure_list" in _tool_names()


class TestAutomationToolsRegistered:
    """Verify Clip Automation tools from Task 5 are in the server registry."""

    def test_clip_automation_create(self):
        assert "clip_automation_create" in _tool_names()

    def test_clip_automation_insert(self):
        assert "clip_automation_insert" in _tool_names()

    def test_clip_automation_get(self):
        assert "clip_automation_get" in _tool_names()

    def test_clip_automation_clear(self):
        assert "clip_automation_clear" in _tool_names()

    def test_all_automation_tools_present(self):
        expected = {
            "clip_automation_create",
            "clip_automation_insert",
            "clip_automation_get",
            "clip_automation_clear",
        }
        assert expected.issubset(_tool_names()), (
            f"Missing automation tools: {expected - _tool_names()}"
        )


class TestAllNewToolsSafeWrapped:
    """Verify all Browser/Configure/Automation tools use _safe() wrapper.

    We check by reading the server source and verifying that each tool
    function body contains '_safe(' call.
    """

    def _get_server_source(self) -> str:
        import inspect

        import src.ableton_control.server as srv
        return inspect.getsource(srv)

    def test_browser_tools_safe_wrapped(self):
        source = self._get_server_source()
        browser_tools = [
            "browser_list_plugins", "browser_list_instruments",
            "browser_list_audio_effects", "browser_list_midi_effects",
            "browser_search", "browser_load_plugin", "browser_plugins_count",
        ]
        for tool_name in browser_tools:
            # Find the function def and check it has _safe(
            func_start = source.find(f"async def {tool_name}(")
            assert func_start != -1, f"Function {tool_name} not found"
            func_body = source[func_start:func_start + 500]
            assert "_safe(" in func_body, f"{tool_name} is NOT wrapped in _safe()"

    def test_configure_tools_safe_wrapped(self):
        source = self._get_server_source()
        configure_tools = ["get_device_parameters_full", "get_device_configure_list"]
        for tool_name in configure_tools:
            func_start = source.find(f"async def {tool_name}(")
            assert func_start != -1, f"Function {tool_name} not found"
            func_body = source[func_start:func_start + 500]
            assert "_safe(" in func_body, f"{tool_name} is NOT wrapped in _safe()"

    def test_automation_tools_safe_wrapped(self):
        source = self._get_server_source()
        automation_tools = [
            "clip_automation_create", "clip_automation_insert",
            "clip_automation_get", "clip_automation_clear",
        ]
        for tool_name in automation_tools:
            func_start = source.find(f"async def {tool_name}(")
            assert func_start != -1, f"Function {tool_name} not found"
            func_body = source[func_start:func_start + 500]
            assert "_safe(" in func_body, f"{tool_name} is NOT wrapped in _safe()"


class TestToolIntegrity:
    def test_no_duplicate_names(self):
        tools = mcp._tool_manager._tools
        names = list(tools.keys())
        assert len(names) == len(set(names))

    def test_all_tools_have_descriptions(self):
        for name, tool in mcp._tool_manager._tools.items():
            assert tool.description, f"Tool '{name}' has no description"

    def test_all_tools_callable(self):
        for name, tool in mcp._tool_manager._tools.items():
            assert callable(tool.fn), f"Tool '{name}' fn is not callable"
