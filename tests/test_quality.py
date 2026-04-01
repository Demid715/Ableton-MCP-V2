"""Tests for audio quality analysis module."""

import numpy as np

from src.audio_analysis.quality import (
    check_phase_issues,
    compare_before_after,
    measure_stereo_width,
)

SR = 44100


def _sine_wave(freq: float = 440.0, duration: float = 1.0, amplitude: float = 0.5) -> np.ndarray:
    t = np.linspace(0, duration, int(SR * duration), endpoint=False)
    return (amplitude * np.sin(2 * np.pi * freq * t)).astype(np.float32)


def _stereo_identical() -> np.ndarray:
    """Stereo with identical L/R (mono-compatible)."""
    mono = _sine_wave()
    return np.column_stack([mono, mono])


def _stereo_inverted() -> np.ndarray:
    """Stereo with inverted phase (L = -R)."""
    mono = _sine_wave()
    return np.column_stack([mono, -mono])


def _stereo_uncorrelated() -> np.ndarray:
    """Stereo with uncorrelated L/R."""
    rng = np.random.default_rng(42)
    left = rng.standard_normal(SR).astype(np.float32)
    right = rng.standard_normal(SR).astype(np.float32)
    return np.column_stack([left, right])


# --- check_phase_issues ---


def test_phase_mono_input():
    audio = _sine_wave()
    result = check_phase_issues(audio, SR)
    assert result["correlation"] == 1.0
    assert result["has_issues"] is False


def test_phase_identical_channels():
    result = check_phase_issues(_stereo_identical(), SR)
    assert result["correlation"] > 0.99
    assert result["has_issues"] is False


def test_phase_inverted_channels():
    result = check_phase_issues(_stereo_inverted(), SR)
    assert result["correlation"] < -0.99
    assert result["has_issues"] is True


def test_phase_uncorrelated():
    result = check_phase_issues(_stereo_uncorrelated(), SR)
    assert -0.3 < result["correlation"] < 0.3
    assert result["has_issues"] is True


def test_phase_silence():
    audio = np.zeros((SR, 2), dtype=np.float32)
    result = check_phase_issues(audio, SR)
    assert result["correlation"] == 1.0  # no signal = no issues


# --- measure_stereo_width ---


def test_stereo_width_mono():
    audio = _sine_wave()
    width = measure_stereo_width(audio, SR)
    assert width == 0.0


def test_stereo_width_identical_channels():
    """Identical L/R = 0% width (pure mono)."""
    width = measure_stereo_width(_stereo_identical(), SR)
    assert width < 1.0


def test_stereo_width_inverted_channels():
    """Inverted L/R = 100% side (maximum width)."""
    width = measure_stereo_width(_stereo_inverted(), SR)
    assert width > 99.0


def test_stereo_width_uncorrelated():
    """Uncorrelated L/R ≈ 50% width."""
    width = measure_stereo_width(_stereo_uncorrelated(), SR)
    assert 30.0 < width < 70.0


def test_stereo_width_silence():
    audio = np.zeros((SR, 2), dtype=np.float32)
    width = measure_stereo_width(audio, SR)
    assert width == 0.0


def test_stereo_width_range():
    for audio_fn in [_stereo_identical, _stereo_inverted, _stereo_uncorrelated]:
        width = measure_stereo_width(audio_fn(), SR)
        assert 0.0 <= width <= 100.0


# --- compare_before_after ---


def test_compare_returns_keys():
    before = _sine_wave(amplitude=0.3)
    after = _sine_wave(amplitude=0.6)
    result = compare_before_after(before, after, SR)
    assert "lufs_diff" in result
    assert "rms_diff_db" in result
    assert "peak_diff_db" in result
    assert "frequency_balance_diff" in result
    assert "phase_before" in result
    assert "phase_after" in result


def test_compare_louder_positive_diff():
    """Louder 'after' should have positive LUFS and RMS diffs."""
    before = _sine_wave(amplitude=0.2, duration=2.0)
    after = _sine_wave(amplitude=0.8, duration=2.0)
    result = compare_before_after(before, after, SR)
    assert result["rms_diff_db"] > 0
    assert result["peak_diff_db"] > 0


def test_compare_identical_zero_diff():
    """Identical signals should have ~0 diffs."""
    audio = _sine_wave(duration=2.0)
    result = compare_before_after(audio, audio, SR)
    assert abs(result["rms_diff_db"]) < 0.1
    assert abs(result["peak_diff_db"]) < 0.1
