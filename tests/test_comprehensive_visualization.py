"""Comprehensive tests for visualization (spectrogram, waveform)."""

import base64

import numpy as np

from src.audio_analysis.visualization import generate_spectrogram, generate_waveform

SR = 44100


def _sine(freq: float = 440.0, duration: float = 1.0, amp: float = 0.5) -> np.ndarray:
    t = np.linspace(0, duration, int(SR * duration), endpoint=False)
    return (amp * np.sin(2 * np.pi * freq * t)).astype(np.float32)


def _stereo(duration: float = 1.0) -> np.ndarray:
    mono = _sine(duration=duration)
    return np.column_stack([mono, mono])


# --- generate_spectrogram ---

class TestGenerateSpectrogram:
    def test_returns_base64_string(self):
        result = generate_spectrogram(_sine(), SR)
        assert isinstance(result, str)
        assert len(result) > 0

    def test_valid_base64(self):
        result = generate_spectrogram(_sine(), SR)
        decoded = base64.b64decode(result)
        # PNG magic bytes
        assert decoded[:4] == b"\x89PNG"

    def test_stereo_input(self):
        result = generate_spectrogram(_stereo(), SR)
        assert isinstance(result, str)
        assert len(result) > 0

    def test_custom_n_fft(self):
        result = generate_spectrogram(_sine(), SR, n_fft=4096)
        assert isinstance(result, str)

    def test_custom_title(self):
        result = generate_spectrogram(_sine(), SR, title="Test Spectrum")
        assert isinstance(result, str)

    def test_short_audio(self):
        audio = _sine(duration=0.1)
        result = generate_spectrogram(audio, SR)
        assert isinstance(result, str)


# --- generate_waveform ---

class TestGenerateWaveform:
    def test_returns_base64_string(self):
        result = generate_waveform(_sine(), SR)
        assert isinstance(result, str)
        assert len(result) > 0

    def test_valid_base64_png(self):
        result = generate_waveform(_sine(), SR)
        decoded = base64.b64decode(result)
        assert decoded[:4] == b"\x89PNG"

    def test_stereo_input(self):
        result = generate_waveform(_stereo(), SR)
        assert isinstance(result, str)

    def test_custom_title(self):
        result = generate_waveform(_sine(), SR, title="My Waveform")
        assert isinstance(result, str)

    def test_short_audio(self):
        audio = _sine(duration=0.1)
        result = generate_waveform(audio, SR)
        assert isinstance(result, str)

    def test_silence(self):
        audio = np.zeros(SR, dtype=np.float32)
        result = generate_waveform(audio, SR)
        assert isinstance(result, str)
