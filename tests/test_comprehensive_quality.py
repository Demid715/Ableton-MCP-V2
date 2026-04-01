"""Comprehensive tests for audio quality analysis (phase, stereo, comparison)."""

import numpy as np

from src.audio_analysis.quality import (
    check_phase_issues,
    compare_before_after,
    measure_stereo_width,
)

SR = 44100


def _sine(freq: float = 440.0, duration: float = 1.0, amp: float = 0.5) -> np.ndarray:
    t = np.linspace(0, duration, int(SR * duration), endpoint=False)
    return (amp * np.sin(2 * np.pi * freq * t)).astype(np.float32)


def _stereo_identical(duration: float = 1.0) -> np.ndarray:
    mono = _sine(duration=duration)
    return np.column_stack([mono, mono])


def _stereo_opposite(duration: float = 1.0) -> np.ndarray:
    mono = _sine(duration=duration)
    return np.column_stack([mono, -mono])


def _stereo_uncorrelated(duration: float = 1.0) -> np.ndarray:
    rng = np.random.default_rng(42)
    n = int(SR * duration)
    left = rng.standard_normal(n).astype(np.float32)
    right = rng.standard_normal(n).astype(np.float32)
    return np.column_stack([left, right])


def _stereo_wide(duration: float = 1.0) -> np.ndarray:
    t = np.linspace(0, duration, int(SR * duration), endpoint=False).astype(np.float32)
    left = 0.5 * np.sin(2 * np.pi * 440 * t)
    right = 0.5 * np.sin(2 * np.pi * 445 * t)  # Slightly detuned
    return np.column_stack([left, right])


def _silence_stereo(duration: float = 1.0) -> np.ndarray:
    n = int(SR * duration)
    return np.zeros((n, 2), dtype=np.float32)


# --- check_phase_issues ---

class TestCheckPhaseIssues:
    def test_mono_returns_perfect_correlation(self):
        result = check_phase_issues(_sine(), SR)
        assert result["correlation"] == 1.0
        assert result["has_issues"] is False

    def test_identical_stereo_perfect_correlation(self):
        result = check_phase_issues(_stereo_identical(), SR)
        assert result["correlation"] > 0.99
        assert result["has_issues"] is False

    def test_opposite_phase_negative_correlation(self):
        result = check_phase_issues(_stereo_opposite(), SR)
        assert result["correlation"] < -0.9
        assert result["has_issues"] is True

    def test_uncorrelated_near_zero(self):
        result = check_phase_issues(_stereo_uncorrelated(), SR)
        assert -0.3 < result["correlation"] < 0.3

    def test_returns_keys(self):
        result = check_phase_issues(_stereo_identical(), SR)
        assert "correlation" in result
        assert "has_issues" in result

    def test_correlation_range(self):
        for audio in [_stereo_identical(), _stereo_opposite(), _stereo_uncorrelated()]:
            result = check_phase_issues(audio, SR)
            assert -1.0 <= result["correlation"] <= 1.0

    def test_silence_stereo_no_issues(self):
        result = check_phase_issues(_silence_stereo(), SR)
        assert result["has_issues"] is False

    def test_wide_stereo_has_correlation(self):
        result = check_phase_issues(_stereo_wide(), SR)
        # Slightly detuned signals still have positive correlation
        assert result["correlation"] > -0.5

    def test_1d_input(self):
        result = check_phase_issues(np.array([1.0, 2.0, 3.0], dtype=np.float32), SR)
        assert result["correlation"] == 1.0

    def test_single_channel_2d(self):
        audio = np.array([[1.0], [2.0], [3.0]], dtype=np.float32)
        result = check_phase_issues(audio, SR)
        assert result["correlation"] == 1.0


# --- measure_stereo_width ---

class TestMeasureStereoWidth:
    def test_mono_returns_zero(self):
        assert measure_stereo_width(_sine(), SR) == 0.0

    def test_identical_stereo_zero_width(self):
        width = measure_stereo_width(_stereo_identical(), SR)
        assert width < 1.0  # Should be near zero

    def test_opposite_phase_max_width(self):
        width = measure_stereo_width(_stereo_opposite(), SR)
        assert width > 95.0  # Nearly 100%

    def test_uncorrelated_moderate_width(self):
        width = measure_stereo_width(_stereo_uncorrelated(), SR)
        assert 30.0 < width < 70.0

    def test_width_in_range(self):
        for audio in [_stereo_identical(), _stereo_opposite(), _stereo_uncorrelated(), _stereo_wide()]:
            width = measure_stereo_width(audio, SR)
            assert 0.0 <= width <= 100.0

    def test_result_is_float(self):
        assert isinstance(measure_stereo_width(_stereo_identical(), SR), float)

    def test_silence_returns_zero(self):
        assert measure_stereo_width(_silence_stereo(), SR) == 0.0

    def test_wide_stereo_has_width(self):
        width = measure_stereo_width(_stereo_wide(), SR)
        assert width > 0.0


# --- compare_before_after ---

class TestCompareBeforeAfter:
    def test_returns_all_keys(self):
        before = _sine(amp=0.3, duration=4.0)
        after = _sine(amp=0.6, duration=4.0)
        result = compare_before_after(before, after, SR)
        assert "lufs_diff" in result
        assert "rms_diff_db" in result
        assert "peak_diff_db" in result
        assert "frequency_balance_diff" in result
        assert "phase_before" in result
        assert "phase_after" in result

    def test_identical_signals_zero_diff(self):
        audio = _sine(duration=4.0)
        result = compare_before_after(audio, audio, SR)
        assert result["lufs_diff"] == 0.0
        assert result["rms_diff_db"] == 0.0
        assert result["peak_diff_db"] == 0.0

    def test_louder_after_positive_diff(self):
        before = _sine(amp=0.2, duration=4.0)
        after = _sine(amp=0.8, duration=4.0)
        result = compare_before_after(before, after, SR)
        assert result["lufs_diff"] > 0.0
        assert result["rms_diff_db"] > 0.0
        assert result["peak_diff_db"] > 0.0

    def test_frequency_balance_diff_is_dict(self):
        before = _sine(freq=200, duration=4.0)
        after = _sine(freq=5000, duration=4.0)
        result = compare_before_after(before, after, SR)
        assert isinstance(result["frequency_balance_diff"], dict)
        assert len(result["frequency_balance_diff"]) > 0

    def test_stereo_inputs(self):
        before = _stereo_identical(duration=4.0)
        after = _stereo_identical(duration=4.0)
        result = compare_before_after(before, after, SR)
        assert "lufs_diff" in result

    def test_values_are_numeric(self):
        before = _sine(duration=4.0)
        after = _sine(amp=0.8, duration=4.0)
        result = compare_before_after(before, after, SR)
        assert isinstance(result["lufs_diff"], float)
        assert isinstance(result["rms_diff_db"], float)
        assert isinstance(result["peak_diff_db"], float)
        assert isinstance(result["phase_before"], float)
        assert isinstance(result["phase_after"], float)
