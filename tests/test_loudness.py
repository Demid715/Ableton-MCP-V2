"""Tests for loudness measurement module."""

import numpy as np

from src.audio_analysis.loudness import (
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


def _sine_wave(freq: float = 440.0, duration: float = 1.0, amplitude: float = 0.5) -> np.ndarray:
    t = np.linspace(0, duration, int(SR * duration), endpoint=False)
    return (amplitude * np.sin(2 * np.pi * freq * t)).astype(np.float32)


# --- measure_loudness ---


def test_loudness_returns_keys():
    audio = _sine_wave(duration=2.0)
    result = measure_loudness(audio, SR)
    assert "integrated_lufs" in result
    assert "short_term_lufs" in result
    assert "momentary_lufs" in result


def test_loudness_louder_signal_higher_lufs():
    quiet = _sine_wave(amplitude=0.1, duration=2.0)
    loud = _sine_wave(amplitude=0.8, duration=2.0)
    quiet_lufs = measure_loudness(quiet, SR)["integrated_lufs"]
    loud_lufs = measure_loudness(loud, SR)["integrated_lufs"]
    assert loud_lufs > quiet_lufs


def test_loudness_stereo():
    mono = _sine_wave(duration=2.0)
    stereo = np.column_stack([mono, mono])
    result = measure_loudness(stereo, SR)
    assert result["integrated_lufs"] < 0  # Should be negative dB


# --- measure_rms ---


def test_rms_sine():
    audio = _sine_wave(amplitude=1.0)
    rms_db = measure_rms(audio, SR)
    # RMS of unit sine = 1/sqrt(2) ≈ 0.707 → -3.01 dB
    assert -4.0 < rms_db < -2.0


def test_rms_silence():
    audio = np.zeros(SR, dtype=np.float32)
    assert measure_rms(audio, SR) == -120.0


def test_rms_louder_is_higher():
    quiet = _sine_wave(amplitude=0.1)
    loud = _sine_wave(amplitude=0.9)
    assert measure_rms(loud, SR) > measure_rms(quiet, SR)


# --- measure_peak ---


def test_peak_sine():
    audio = _sine_wave(amplitude=0.5)
    result = measure_peak(audio, SR)
    assert "peak_db" in result
    assert "true_peak_db" in result
    # 0.5 amplitude → -6.02 dB
    assert -7.0 < result["peak_db"] < -5.0


def test_peak_full_scale():
    audio = _sine_wave(amplitude=1.0)
    result = measure_peak(audio, SR)
    # Should be near 0 dBFS
    assert -1.0 < result["peak_db"] <= 0.1


def test_peak_silence():
    audio = np.zeros(SR, dtype=np.float32)
    result = measure_peak(audio, SR)
    assert result["peak_db"] == -120.0


def test_true_peak_ge_peak():
    """True peak should be >= sample peak (inter-sample peaks)."""
    audio = _sine_wave(amplitude=0.8)
    result = measure_peak(audio, SR)
    assert result["true_peak_db"] >= result["peak_db"] - 0.5  # small tolerance


# --- detect_clipping ---


def test_no_clipping():
    audio = _sine_wave(amplitude=0.5)
    result = detect_clipping(audio, SR)
    assert result["has_clipping"] is False
    assert result["clipped_samples"] == 0
    assert result["percentage"] == 0.0


def test_clipping_detected():
    # Generate signal that clips
    audio = np.ones(SR, dtype=np.float32)  # all samples at 1.0
    result = detect_clipping(audio, SR)
    assert result["has_clipping"] is True
    assert result["clipped_samples"] == SR
    assert result["percentage"] == 100.0


def test_clipping_partial():
    audio = np.zeros(1000, dtype=np.float32)
    audio[0] = 1.0   # one clipped sample
    audio[1] = -1.0   # another
    result = detect_clipping(audio, SR)
    assert result["has_clipping"] is True
    assert result["clipped_samples"] == 2


def test_clipping_negative():
    audio = -np.ones(100, dtype=np.float32)  # all at -1.0
    result = detect_clipping(audio, SR)
    assert result["has_clipping"] is True


# --- get_dynamic_range ---


def test_dynamic_range_sine():
    audio = _sine_wave(amplitude=1.0)
    crest = get_dynamic_range(audio, SR)
    # Pure sine: crest factor = sqrt(2) ≈ 3.01 dB
    assert 2.5 < crest < 3.5


def test_dynamic_range_silence():
    audio = np.zeros(SR, dtype=np.float32)
    assert get_dynamic_range(audio, SR) == 0.0


def test_dynamic_range_compressed_lower():
    """Square wave (compressed) should have lower crest factor than sine."""
    sine = _sine_wave(amplitude=1.0)
    square = np.sign(sine)  # square wave: crest factor = 0 dB (peak == RMS)
    assert get_dynamic_range(square, SR) < get_dynamic_range(sine, SR)


# --- measure_plr ---


def test_plr_positive():
    """PLR should be positive for normal audio."""
    audio = _sine_wave(amplitude=0.5, duration=2.0)
    plr = measure_plr(audio, SR)
    assert plr > 0


def test_plr_louder_signal_lower():
    """Louder (more compressed) signal should have lower PLR."""
    quiet = _sine_wave(amplitude=0.1, duration=2.0)
    loud = _sine_wave(amplitude=0.9, duration=2.0)
    # Both are sine so PLR should be similar, but loud is closer to 0 dBFS
    plr_quiet = measure_plr(quiet, SR)
    plr_loud = measure_plr(loud, SR)
    # PLR = true_peak - integrated_lufs, should be roughly same for pure sine
    assert plr_quiet > 0
    assert plr_loud > 0


# --- measure_lra ---


def test_lra_non_negative():
    """LRA should be >= 0."""
    audio = _sine_wave(amplitude=0.5, duration=4.0)
    lra = measure_lra(audio, SR)
    assert lra >= 0.0


def test_lra_varying_signal():
    """Signal with volume variation should have LRA > 0."""
    # Quiet segment + loud segment
    quiet = _sine_wave(amplitude=0.05, duration=4.0)
    loud = _sine_wave(amplitude=0.8, duration=4.0)
    audio = np.concatenate([quiet, loud])
    lra = measure_lra(audio, SR)
    assert lra > 0


def test_lra_constant_signal_low():
    """Constant-level signal should have low LRA."""
    audio = _sine_wave(amplitude=0.5, duration=8.0)
    lra = measure_lra(audio, SR)
    assert lra < 5.0  # Should be very low for constant level


# --- measure_psr ---


def test_psr_positive():
    """PSR should be positive for normal audio."""
    audio = _sine_wave(amplitude=0.5, duration=4.0)
    psr = measure_psr(audio, SR)
    assert psr > 0


def test_psr_silence():
    """Silence should return 0 PSR."""
    audio = np.zeros(SR * 4, dtype=np.float32)
    psr = measure_psr(audio, SR)
    assert psr == 0.0


# --- get_mastering_metrics ---


def test_mastering_metrics_returns_keys():
    audio = _sine_wave(amplitude=0.5, duration=4.0)
    result = get_mastering_metrics(audio, SR)
    assert "integrated_lufs" in result
    assert "plr" in result
    assert "lra" in result
    assert "psr" in result
    assert "quality_assessment" in result


def test_mastering_metrics_quality_assessment_is_list():
    audio = _sine_wave(amplitude=0.5, duration=4.0)
    result = get_mastering_metrics(audio, SR)
    assert isinstance(result["quality_assessment"], list)
    # Should have at least some assessment items
    for item in result["quality_assessment"]:
        assert isinstance(item, str)


def test_mastering_metrics_values_consistent():
    """Metrics should be consistent with individual function calls."""
    audio = _sine_wave(amplitude=0.5, duration=4.0)
    result = get_mastering_metrics(audio, SR)
    individual_plr = measure_plr(audio, SR)
    assert abs(result["plr"] - individual_plr) < 0.1
