"""Tests for audio visualization module."""

import base64

import numpy as np

from src.audio_analysis.visualization import generate_spectrogram, generate_waveform

SR = 44100


def _sine_wave(freq: float = 440.0, duration: float = 1.0) -> np.ndarray:
    t = np.linspace(0, duration, int(SR * duration), endpoint=False)
    return (0.5 * np.sin(2 * np.pi * freq * t)).astype(np.float32)


# --- generate_spectrogram ---


def test_spectrogram_returns_base64():
    audio = _sine_wave()
    result = generate_spectrogram(audio, SR)
    assert isinstance(result, str)
    # Should be valid base64
    decoded = base64.b64decode(result)
    assert len(decoded) > 0


def test_spectrogram_is_png():
    audio = _sine_wave()
    result = generate_spectrogram(audio, SR)
    decoded = base64.b64decode(result)
    # PNG magic bytes
    assert decoded[:4] == b"\x89PNG"


def test_spectrogram_compact_size():
    audio = _sine_wave(duration=5.0)
    result = generate_spectrogram(audio, SR)
    decoded = base64.b64decode(result)
    assert len(decoded) < 200_000  # Under 200KB


def test_spectrogram_stereo():
    mono = _sine_wave()
    stereo = np.column_stack([mono, mono])
    result = generate_spectrogram(stereo, SR)
    assert isinstance(result, str)
    assert len(result) > 0


def test_spectrogram_custom_title():
    audio = _sine_wave()
    result = generate_spectrogram(audio, SR, title="My Spectrogram")
    assert isinstance(result, str)


# --- generate_waveform ---


def test_waveform_returns_base64():
    audio = _sine_wave()
    result = generate_waveform(audio, SR)
    assert isinstance(result, str)
    decoded = base64.b64decode(result)
    assert len(decoded) > 0


def test_waveform_is_png():
    audio = _sine_wave()
    result = generate_waveform(audio, SR)
    decoded = base64.b64decode(result)
    assert decoded[:4] == b"\x89PNG"


def test_waveform_compact_size():
    audio = _sine_wave(duration=5.0)
    result = generate_waveform(audio, SR)
    decoded = base64.b64decode(result)
    assert len(decoded) < 200_000


def test_waveform_stereo():
    mono = _sine_wave()
    stereo = np.column_stack([mono, mono])
    result = generate_waveform(stereo, SR)
    assert isinstance(result, str)


def test_waveform_silence():
    audio = np.zeros(SR, dtype=np.float32)
    result = generate_waveform(audio, SR)
    assert isinstance(result, str)
    assert len(result) > 0
