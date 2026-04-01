"""Tests for audio capture module."""

from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from src.audio_analysis.capture import (
    MAX_DURATION_SEC,
    AudioCapture,
    AudioCaptureError,
)


@pytest.fixture
def capture():
    return AudioCapture(sample_rate=44100, channels=2)


# --- list_audio_devices ---


def test_list_audio_devices(capture):
    mock_devices = [
        {"name": "Focusrite USB", "max_input_channels": 2, "default_samplerate": 44100.0},
        {"name": "CABLE Output (VB-Audio)", "max_input_channels": 2, "default_samplerate": 44100.0},
        {"name": "Speakers", "max_input_channels": 0, "default_samplerate": 44100.0},  # output only
    ]
    with patch("src.audio_analysis.capture.sd.query_devices", return_value=mock_devices):
        devices = capture.list_audio_devices()

    assert len(devices) == 2  # only input devices
    assert devices[0]["name"] == "Focusrite USB"
    assert devices[0]["is_vbcable"] is False
    assert devices[1]["name"] == "CABLE Output (VB-Audio)"
    assert devices[1]["is_vbcable"] is True


def test_list_audio_devices_empty(capture):
    with patch("src.audio_analysis.capture.sd.query_devices", return_value=[]):
        devices = capture.list_audio_devices()
    assert devices == []


def test_list_audio_devices_query_error(capture):
    with patch("src.audio_analysis.capture.sd.query_devices", side_effect=RuntimeError("no audio")):
        devices = capture.list_audio_devices()
    assert devices == []


# --- find_vbcable_device ---


def test_find_vbcable_found(capture):
    mock_devices = [
        {"name": "Mic", "max_input_channels": 1, "default_samplerate": 44100.0},
        {"name": "CABLE Output (VB-Audio Virtual Cable)", "max_input_channels": 2, "default_samplerate": 44100.0},
    ]
    with patch("src.audio_analysis.capture.sd.query_devices", return_value=mock_devices):
        dev = capture.find_vbcable_device()

    assert dev is not None
    assert dev["is_vbcable"] is True
    assert "VB-Audio" in dev["name"]


def test_find_vbcable_not_found(capture):
    mock_devices = [
        {"name": "Focusrite", "max_input_channels": 2, "default_samplerate": 44100.0},
    ]
    with patch("src.audio_analysis.capture.sd.query_devices", return_value=mock_devices):
        dev = capture.find_vbcable_device()

    assert dev is None


# --- _is_vbcable ---


def test_is_vbcable_matches():
    assert AudioCapture._is_vbcable("CABLE Output (VB-Audio Virtual Cable)") is True
    assert AudioCapture._is_vbcable("vb-audio something") is True
    assert AudioCapture._is_vbcable("Virtual Cable Input") is True


def test_is_vbcable_no_match():
    assert AudioCapture._is_vbcable("Focusrite USB Audio") is False
    assert AudioCapture._is_vbcable("Microphone") is False


# --- capture_audio validation ---


def test_capture_zero_duration(capture):
    with pytest.raises(AudioCaptureError, match="positive"):
        capture.capture_audio(0.0)


def test_capture_negative_duration(capture):
    with pytest.raises(AudioCaptureError, match="positive"):
        capture.capture_audio(-5.0)


def test_capture_exceeds_max_duration(capture):
    with pytest.raises(AudioCaptureError, match="exceeds maximum"):
        capture.capture_audio(MAX_DURATION_SEC + 1)


def test_capture_max_duration_allowed(capture):
    """30 seconds should be accepted (boundary test)."""
    fake_audio = np.zeros((44100 * 30, 2), dtype=np.float32)
    with patch("src.audio_analysis.capture.sd.rec", return_value=fake_audio), \
         patch("src.audio_analysis.capture.sd.wait"), \
         patch("src.audio_analysis.capture.sd.default", MagicMock(device=[0, 0])), \
         patch("src.audio_analysis.capture.sd.query_devices", return_value=[]):
        result = capture.capture_audio(30.0, device_id=0)
    assert result.shape == (44100 * 30, 2)


# --- capture_audio with device_id ---


def test_capture_with_device_id(capture):
    fake_audio = np.zeros((44100, 2), dtype=np.float32)
    with patch("src.audio_analysis.capture.sd.rec", return_value=fake_audio) as mock_rec, \
         patch("src.audio_analysis.capture.sd.wait"):
        result = capture.capture_audio(1.0, device_id=5)

    mock_rec.assert_called_once_with(
        frames=44100, samplerate=44100, channels=2, dtype="float32", device=5,
    )
    assert result.shape == (44100, 2)


# --- capture_audio with device_name ---


def test_capture_with_device_name(capture):
    mock_devices = [
        {"name": "Focusrite USB Audio", "max_input_channels": 2, "default_samplerate": 44100.0},
    ]
    fake_audio = np.zeros((44100, 2), dtype=np.float32)
    with patch("src.audio_analysis.capture.sd.query_devices", return_value=mock_devices), \
         patch("src.audio_analysis.capture.sd.rec", return_value=fake_audio) as mock_rec, \
         patch("src.audio_analysis.capture.sd.wait"):
        result = capture.capture_audio(1.0, device_name="Focusrite")

    mock_rec.assert_called_once_with(
        frames=44100, samplerate=44100, channels=2, dtype="float32", device=0,
    )
    assert result.shape == (44100, 2)


def test_capture_device_name_not_found(capture):
    mock_devices = [
        {"name": "Focusrite", "max_input_channels": 2, "default_samplerate": 44100.0},
    ]
    with patch("src.audio_analysis.capture.sd.query_devices", return_value=mock_devices):
        with pytest.raises(AudioCaptureError, match="not found"):
            capture.capture_audio(1.0, device_name="NonExistent")


# --- capture_audio auto-detect VB-Audio ---


def test_capture_auto_vbcable(capture):
    mock_devices = [
        {"name": "Focusrite", "max_input_channels": 2, "default_samplerate": 44100.0},
        {"name": "CABLE Output (VB-Audio)", "max_input_channels": 2, "default_samplerate": 44100.0},
    ]
    fake_audio = np.zeros((44100, 2), dtype=np.float32)
    with patch("src.audio_analysis.capture.sd.query_devices", return_value=mock_devices), \
         patch("src.audio_analysis.capture.sd.rec", return_value=fake_audio) as mock_rec, \
         patch("src.audio_analysis.capture.sd.wait"):
        capture.capture_audio(1.0)

    # Should pick VB-Audio device (index 1)
    mock_rec.assert_called_once_with(
        frames=44100, samplerate=44100, channels=2, dtype="float32", device=1,
    )


# --- capture_audio fallback to default ---


def test_capture_fallback_to_default(capture):
    mock_devices = [
        {"name": "Focusrite", "max_input_channels": 2, "default_samplerate": 44100.0},
    ]
    fake_audio = np.zeros((44100, 2), dtype=np.float32)
    with patch("src.audio_analysis.capture.sd.query_devices", return_value=mock_devices), \
         patch("src.audio_analysis.capture.sd.default", MagicMock(device=[0, 0])), \
         patch("src.audio_analysis.capture.sd.rec", return_value=fake_audio) as mock_rec, \
         patch("src.audio_analysis.capture.sd.wait"):
        capture.capture_audio(1.0)

    mock_rec.assert_called_once_with(
        frames=44100, samplerate=44100, channels=2, dtype="float32", device=0,
    )


# --- capture_audio no device at all ---


def test_capture_no_device_error(capture):
    with patch("src.audio_analysis.capture.sd.query_devices", return_value=[]), \
         patch("src.audio_analysis.capture.sd.default", MagicMock(device=[None, None])):
        with pytest.raises(AudioCaptureError, match="No audio input device"):
            capture.capture_audio(1.0)


# --- capture_audio recording error ---


def test_capture_recording_error(capture):
    with patch("src.audio_analysis.capture.sd.rec", side_effect=RuntimeError("device busy")), \
         patch("src.audio_analysis.capture.sd.wait"):
        with pytest.raises(AudioCaptureError, match="Recording failed"):
            capture.capture_audio(1.0, device_id=0)
