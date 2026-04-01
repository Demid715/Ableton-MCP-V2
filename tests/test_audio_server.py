"""Tests for Audio Analysis MCP Server — tool registration and error handling."""

import numpy as np
import pytest

from src.audio_analysis.capture import AudioCaptureError
from src.audio_analysis.server import _audio_buffer, _get_audio, mcp

# --- Tool registration ---


def test_tools_registered():
    tools = mcp._tool_manager._tools
    assert len(tools) >= 20


def test_capture_tools_exist():
    tools = set(mcp._tool_manager._tools.keys())
    assert {"list_audio_devices", "capture_audio"}.issubset(tools)


def test_spectrum_tools_exist():
    tools = set(mcp._tool_manager._tools.keys())
    expected = {
        "analyze_spectrum", "get_frequency_balance",
        "detect_resonances", "get_spectral_features",
    }
    assert expected.issubset(tools)


def test_loudness_tools_exist():
    tools = set(mcp._tool_manager._tools.keys())
    expected = {
        "measure_loudness", "measure_rms", "measure_peak",
        "detect_clipping", "get_dynamic_range",
        "measure_plr", "measure_lra", "measure_psr",
        "get_mastering_metrics",
    }
    assert expected.issubset(tools)


def test_rhythm_tools_exist():
    tools = set(mcp._tool_manager._tools.keys())
    expected = {"detect_tempo", "detect_beats", "detect_onsets"}
    assert expected.issubset(tools)


def test_pitch_tools_exist():
    tools = set(mcp._tool_manager._tools.keys())
    expected = {"detect_key", "detect_chords", "track_pitch", "estimate_tuning"}
    assert expected.issubset(tools)


def test_quality_tools_exist():
    tools = set(mcp._tool_manager._tools.keys())
    expected = {"check_phase_issues", "measure_stereo_width"}
    assert expected.issubset(tools)


def test_conversion_tools_exist():
    tools = set(mcp._tool_manager._tools.keys())
    assert "audio_to_midi" in tools


def test_visualization_tools_exist():
    tools = set(mcp._tool_manager._tools.keys())
    expected = {"generate_spectrogram", "generate_waveform"}
    assert expected.issubset(tools)


# --- _get_audio buffer ---


def test_get_audio_no_data():
    _audio_buffer["data"] = None
    with pytest.raises(AudioCaptureError, match="No audio captured"):
        _get_audio()


def test_get_audio_with_data():
    fake = np.zeros((44100, 2), dtype=np.float32)
    _audio_buffer["data"] = fake
    result = _get_audio()
    assert result is fake
    # Cleanup
    _audio_buffer["data"] = None


# --- All tools have descriptions ---


def test_all_tools_have_descriptions():
    for name, tool in mcp._tool_manager._tools.items():
        assert tool.description, f"Tool '{name}' has no description"
