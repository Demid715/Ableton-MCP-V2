"""Tests for Ableton Control MCP Server — tool registration and error handling."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

# Patch OSC client before importing server to avoid real UDP connections
with patch("src.ableton_control.server.AbletonOSCClient") as MockOSC, \
     patch("src.ableton_control.server.load_config") as MockConfig:
    mock_osc_instance = MagicMock()
    mock_osc_instance.send = MagicMock()
    mock_osc_instance.query = AsyncMock()
    MockOSC.return_value = mock_osc_instance
    MockConfig.return_value = MagicMock()
    MockConfig.return_value.osc = MagicMock()

    from src.ableton_control.server import (
        _safe,
        mcp,
    )


# --- Tool registration ---


def test_tools_registered():
    tools = mcp._tool_manager._tools
    assert len(tools) >= 40


def test_transport_tools_exist():
    tools = set(mcp._tool_manager._tools.keys())
    expected = {"transport_play", "transport_stop", "transport_record", "set_tempo", "get_transport_state"}
    assert expected.issubset(tools)


def test_track_tools_exist():
    tools = set(mcp._tool_manager._tools.keys())
    expected = {
        "list_tracks", "create_midi_track", "create_audio_track",
        "delete_track", "rename_track", "set_track_volume",
        "set_track_pan", "mute_track", "solo_track", "arm_track", "set_track_send",
    }
    assert expected.issubset(tools)


def test_device_tools_exist():
    tools = set(mcp._tool_manager._tools.keys())
    expected = {
        "list_devices", "get_device_parameters", "set_device_parameter",
        "add_device", "remove_device", "enable_device", "disable_device",
    }
    assert expected.issubset(tools)


def test_clip_tools_exist():
    tools = set(mcp._tool_manager._tools.keys())
    expected = {
        "list_clips", "create_midi_clip", "add_notes_to_clip",
        "get_clip_notes", "remove_notes_from_clip", "set_clip_name",
        "duplicate_clip", "quantize_clip",
    }
    assert expected.issubset(tools)


def test_scene_tools_exist():
    tools = set(mcp._tool_manager._tools.keys())
    expected = {"list_scenes", "fire_scene", "create_scene"}
    assert expected.issubset(tools)


def test_mixer_tools_exist():
    tools = set(mcp._tool_manager._tools.keys())
    expected = {"get_master_volume", "set_master_volume", "get_mixer_state", "get_project_info"}
    assert expected.issubset(tools)


def test_midi_generator_tools_exist():
    tools = set(mcp._tool_manager._tools.keys())
    expected = {
        "generate_drums", "generate_bass", "generate_chords", "generate_chord",
        "generate_melody_line", "list_progressions", "get_progression_chords",
    }
    assert expected.issubset(tools)


# --- _safe error handling ---


@pytest.mark.asyncio
async def test_safe_timeout_error():
    async def fail():
        raise TimeoutError("timeout")

    result = await _safe(fail())
    assert isinstance(result, dict)
    assert "error" in result
    assert "not responding" in result["error"]


@pytest.mark.asyncio
async def test_safe_generic_error():
    async def fail():
        raise RuntimeError("something broke")

    result = await _safe(fail())
    assert isinstance(result, dict)
    assert "error" in result
    assert "something broke" in result["error"]


@pytest.mark.asyncio
async def test_safe_success():
    async def ok():
        return "ok"

    result = await _safe(ok())
    assert result == "ok"


# --- Tool descriptions ---


def test_all_tools_have_descriptions():
    for name, tool in mcp._tool_manager._tools.items():
        assert tool.description, f"Tool '{name}' has no description"
