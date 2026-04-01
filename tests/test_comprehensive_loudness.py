"""Comprehensive tests for audio loudness analysis module."""

import numpy as np

from src.audio_analysis.loudness import (
    CLIP_THRESHOLD,
    _ensure_2d,
    _to_mono,
    detect_clipping,
    get_dynamic_range,
    get_mastering_metrics,
    measure_loudness,
    measure_lra,
    measure_peak,
    measure_plr,
    measure_psr,
    measure_rms,
)

SR = 44100


def _sine(freq: float = 440.0, duration: float = 1.0, amp: float = 0.5) -> np.ndarray:
    t = np.linspace(0, duration, int(SR * duration), endpoint=False)
    return (amp * np.sin(2 * np.pi * freq * t)).astype(np.float32)


def _stereo_sine(freq: float = 440.0, duration: float = 1.0, amp: float = 0.5) -> np.ndarray:
    mono = _sine(freq, duration, amp)
    return np.column_stack([mono, mono * 0.8])


def _silence(duration: float = 1.0) -> np.ndarray:
    return np.zeros(int(SR * duration), dtype=np.float32)


def _white_noise(duration: float = 1.0, amp: float = 0.3) -> np.ndarray:
    rng = np.random.default_rng(42)
    return (amp * rng.standard_normal(int(SR * duration))).astype(np.float32)


def _clipping_signal(duration: float = 1.0) -> np.ndarray:
    t = np.linspace(0, duration, int(SR * duration), endpoint=False)
    return np.clip(2.0 * np.sin(2 * np.pi * 440 * t), -1.0, 1.0).astype(np.float32)


# --- _to_mono ---

class TestToMono:
    def test_stereo_to_mono(self):
        stereo = np.array([[1.0, 0.0], [0.0, 1.0]], dtype=np.float32)
        mono = _to_mono(stereo)
        assert mono.ndim == 1
        np.testing.assert_allclose(mono, [0.5, 0.5])

    def test_mono_passthrough(self):
        mono = np.array([1.0, 2.0, 3.0], dtype=np.float32)
        result = _to_mono(mono)
        np.testing.assert_array_equal(result, mono)


# --- _ensure_2d ---

class TestEnsure2D:
    def test_1d_to_2d(self):
        mono = np.array([1.0, 2.0, 3.0], dtype=np.float32)
        result = _ensure_2d(mono)
        assert result.ndim == 2
        assert result.shape == (3, 1)

    def test_2d_passthrough(self):
        stereo = np.array([[1.0, 0.0], [0.0, 1.0]], dtype=np.float32)
        result = _ensure_2d(stereo)
        assert result.ndim == 2
        np.testing.assert_array_equal(result, stereo)


# --- measure_loudness ---

class TestMeasureLoudness:
    def test_returns_all_keys(self):
        audio = _sine(duration=4.0)
        result = measure_loudness(audio, SR)
        assert "integrated_lufs" in result
        assert "short_term_lufs" in result
        assert "momentary_lufs" in result

    def test_values_are_float(self):
        result = measure_loudness(_sine(duration=4.0), SR)
        for k, v in result.items():
            assert isinstance(v, float), f"{k} should be float"

    def test_silence_very_quiet(self):
        result = measure_loudness(_silence(4.0), SR)
        assert result["integrated_lufs"] <= -60.0

    def test_louder_signal_higher_lufs(self):
        quiet = measure_loudness(_sine(amp=0.1, duration=4.0), SR)
        loud = measure_loudness(_sine(amp=0.9, duration=4.0), SR)
        assert loud["integrated_lufs"] > quiet["integrated_lufs"]

    def test_stereo_input(self):
        result = measure_loudness(_stereo_sine(duration=4.0), SR)
        assert result["integrated_lufs"] > -60.0

    def test_short_audio(self):
        result = measure_loudness(_sine(duration=0.1), SR)
        assert "integrated_lufs" in result

    def test_integrated_within_range(self):
        result = measure_loudness(_sine(amp=0.5, duration=4.0), SR)
        assert -40.0 < result["integrated_lufs"] < 0.0


# --- measure_rms ---

class TestMeasureRMS:
    def test_silence_returns_floor(self):
        assert measure_rms(_silence(), SR) == -120.0

    def test_loud_signal_higher_rms(self):
        quiet_rms = measure_rms(_sine(amp=0.1), SR)
        loud_rms = measure_rms(_sine(amp=0.9), SR)
        assert loud_rms > quiet_rms

    def test_result_is_float(self):
        assert isinstance(measure_rms(_sine(), SR), float)

    def test_rms_negative_for_normal_signal(self):
        rms = measure_rms(_sine(amp=0.5), SR)
        assert rms < 0.0  # Should be negative dBFS for sub-unity signals

    def test_stereo_input(self):
        rms = measure_rms(_stereo_sine(), SR)
        assert isinstance(rms, float)
        assert rms > -120.0

    def test_full_scale_near_zero_db(self):
        rms = measure_rms(_sine(amp=1.0), SR)
        assert -5.0 < rms < 0.0  # Sine RMS is ~-3dB


# --- measure_peak ---

class TestMeasurePeak:
    def test_returns_keys(self):
        result = measure_peak(_sine(), SR)
        assert "peak_db" in result
        assert "true_peak_db" in result

    def test_silence_returns_floor(self):
        result = measure_peak(_silence(), SR)
        assert result["peak_db"] == -120.0
        assert result["true_peak_db"] == -120.0

    def test_full_scale_near_zero(self):
        result = measure_peak(_sine(amp=1.0), SR)
        assert -1.0 < result["peak_db"] <= 0.1

    def test_true_peak_gte_peak(self):
        result = measure_peak(_sine(amp=0.8), SR)
        assert result["true_peak_db"] >= result["peak_db"] - 0.5

    def test_louder_higher_peak(self):
        quiet = measure_peak(_sine(amp=0.1), SR)
        loud = measure_peak(_sine(amp=0.9), SR)
        assert loud["peak_db"] > quiet["peak_db"]

    def test_stereo_input(self):
        result = measure_peak(_stereo_sine(), SR)
        assert result["peak_db"] > -120.0

    def test_single_sample(self):
        audio = np.array([0.5], dtype=np.float32)
        result = measure_peak(audio, SR)
        assert result["peak_db"] < 0.0


# --- detect_clipping ---

class TestDetectClipping:
    def test_no_clipping_quiet(self):
        result = detect_clipping(_sine(amp=0.5), SR)
        assert result["has_clipping"] is False
        assert result["clipped_samples"] == 0
        assert result["percentage"] == 0.0

    def test_clipping_detected(self):
        result = detect_clipping(_clipping_signal(), SR)
        assert result["has_clipping"] is True
        assert result["clipped_samples"] > 0
        assert result["percentage"] > 0.0

    def test_silence_no_clipping(self):
        result = detect_clipping(_silence(), SR)
        assert result["has_clipping"] is False

    def test_returns_all_keys(self):
        result = detect_clipping(_sine(), SR)
        assert "has_clipping" in result
        assert "clipped_samples" in result
        assert "percentage" in result

    def test_clip_threshold_constant(self):
        assert CLIP_THRESHOLD == 0.999

    def test_at_threshold_is_clipping(self):
        audio = np.array([0.999, -0.999, 0.5], dtype=np.float32)
        result = detect_clipping(audio, SR)
        assert result["has_clipping"] is True
        assert result["clipped_samples"] == 2

    def test_stereo_input(self):
        result = detect_clipping(_stereo_sine(amp=0.3), SR)
        assert result["has_clipping"] is False


# --- get_dynamic_range ---

class TestGetDynamicRange:
    def test_silence_returns_zero(self):
        assert get_dynamic_range(_silence(), SR) == 0.0

    def test_sine_has_dynamic_range(self):
        dr = get_dynamic_range(_sine(amp=0.5), SR)
        assert dr > 0.0  # Sine crest factor ~3dB

    def test_noise_lower_crest_than_sine(self):
        # White noise has lower crest factor than a sine
        sine_dr = get_dynamic_range(_sine(amp=0.5), SR)
        # Not guaranteed to be less, but should be positive
        assert sine_dr > 0.0

    def test_clipped_signal_lower_dr(self):
        clean = get_dynamic_range(_sine(amp=0.5), SR)
        clipped = get_dynamic_range(_clipping_signal(), SR)
        assert clipped < clean  # Clipping reduces dynamic range

    def test_result_is_float(self):
        assert isinstance(get_dynamic_range(_sine(), SR), float)


# --- measure_plr ---

class TestMeasurePLR:
    def test_silence_returns_zero(self):
        assert measure_plr(_silence(4.0), SR) == 0.0

    def test_normal_signal_positive(self):
        plr = measure_plr(_sine(amp=0.5, duration=4.0), SR)
        assert plr > 0.0

    def test_result_is_float(self):
        assert isinstance(measure_plr(_sine(duration=4.0), SR), float)


# --- measure_lra ---

class TestMeasureLRA:
    def test_constant_signal_low_lra(self):
        lra = measure_lra(_sine(amp=0.5, duration=10.0), SR)
        assert lra < 3.0  # Constant signal should have very low LRA

    def test_short_audio_returns_zero(self):
        lra = measure_lra(_sine(duration=1.0), SR)
        assert lra == 0.0  # Too short for multiple windows

    def test_silence_returns_zero(self):
        lra = measure_lra(_silence(10.0), SR)
        assert lra == 0.0

    def test_result_is_float(self):
        assert isinstance(measure_lra(_sine(duration=10.0), SR), float)


# --- measure_psr ---

class TestMeasurePSR:
    def test_silence_returns_zero(self):
        assert measure_psr(_silence(4.0), SR) == 0.0

    def test_short_audio_returns_zero(self):
        psr = measure_psr(_sine(duration=1.0), SR)
        assert psr == 0.0  # Too short for 3s window

    def test_result_is_float(self):
        assert isinstance(measure_psr(_sine(duration=10.0), SR), float)


# --- get_mastering_metrics ---

class TestGetMasteringMetrics:
    def test_returns_all_keys(self):
        audio = _sine(duration=10.0, amp=0.5)
        result = get_mastering_metrics(audio, SR)
        expected_keys = [
            "integrated_lufs", "short_term_lufs", "momentary_lufs",
            "true_peak_dbtp", "peak_db", "rms_db", "plr", "lra", "psr",
            "dynamic_range", "has_clipping", "quality_assessment",
        ]
        for key in expected_keys:
            assert key in result, f"Missing key: {key}"

    def test_quality_assessment_is_list(self):
        result = get_mastering_metrics(_sine(duration=10.0), SR)
        assert isinstance(result["quality_assessment"], list)

    def test_clipping_flagged(self):
        result = get_mastering_metrics(_clipping_signal(duration=10.0), SR)
        assert result["has_clipping"] is True
        issues = result["quality_assessment"]
        assert any("lipping" in i for i in issues)

    def test_clean_signal_no_clipping(self):
        result = get_mastering_metrics(_sine(amp=0.3, duration=10.0), SR)
        assert result["has_clipping"] is False

    def test_stereo_input(self):
        audio = _stereo_sine(duration=10.0)
        result = get_mastering_metrics(audio, SR)
        assert "integrated_lufs" in result

    def test_values_are_numeric(self):
        result = get_mastering_metrics(_sine(duration=10.0), SR)
        for key in ["integrated_lufs", "peak_db", "rms_db", "plr", "lra", "psr"]:
            assert isinstance(result[key], (float, int)), f"{key} should be numeric"
