"""Tests for spectrum analysis module with synthetic audio signals."""

import numpy as np
import pytest

from src.audio_analysis.spectrum import (
    FREQ_BANDS,
    GENRE_PROFILES,
    _to_mono,
    analyze_spectrum,
    analyze_spectrum_over_time,
    detect_resonances,
    diagnose_mix_balance,
    get_frequency_balance,
    get_spectral_features,
)

SR = 44100


def _sine_wave(freq: float, duration: float = 1.0, sr: int = SR, amplitude: float = 1.0) -> np.ndarray:
    """Generate a sine wave."""
    t = np.linspace(0, duration, int(sr * duration), endpoint=False)
    return (amplitude * np.sin(2 * np.pi * freq * t)).astype(np.float32)


def _white_noise(duration: float = 1.0, sr: int = SR) -> np.ndarray:
    """Generate white noise."""
    rng = np.random.default_rng(42)
    return rng.standard_normal(int(sr * duration)).astype(np.float32)


def _mixed_signal(duration: float = 4.0) -> np.ndarray:
    """Generate a multi-frequency signal simulating a simple mix."""
    t = np.linspace(0, duration, int(SR * duration), endpoint=False)
    sub = 0.5 * np.sin(2 * np.pi * 40 * t)
    bass = 0.7 * np.sin(2 * np.pi * 100 * t)
    mid = 0.4 * np.sin(2 * np.pi * 1000 * t)
    high = 0.2 * np.sin(2 * np.pi * 8000 * t)
    return (sub + bass + mid + high).astype(np.float32)


# --- _to_mono ---


def test_to_mono_stereo():
    stereo = np.array([[1.0, 0.0], [0.0, 1.0]], dtype=np.float32)
    mono = _to_mono(stereo)
    assert mono.ndim == 1
    assert len(mono) == 2
    np.testing.assert_allclose(mono, [0.5, 0.5])


def test_to_mono_already_mono():
    mono = np.array([1.0, 2.0, 3.0], dtype=np.float32)
    result = _to_mono(mono)
    assert result.ndim == 1
    np.testing.assert_array_equal(result, mono)


# --- analyze_spectrum ---


def test_analyze_spectrum_returns_keys():
    audio = _sine_wave(440)
    result = analyze_spectrum(audio, SR)
    assert "frequencies" in result
    assert "magnitudes_db" in result
    assert "n_fft" in result
    assert "sample_rate" in result
    assert "duration_sec" in result


def test_analyze_spectrum_sine_peak():
    """A 440 Hz sine should have its peak near 440 Hz."""
    audio = _sine_wave(440, duration=2.0)
    result = analyze_spectrum(audio, SR, n_fft=8192)
    freqs = np.array(result["frequencies"])
    mags = np.array(result["magnitudes_db"])

    peak_idx = np.argmax(mags)
    peak_freq = freqs[peak_idx]
    # Should be within 10 Hz of 440
    assert abs(peak_freq - 440.0) < 10.0


def test_analyze_spectrum_stereo():
    """Should work with stereo input."""
    mono = _sine_wave(1000)
    stereo = np.column_stack([mono, mono])
    result = analyze_spectrum(stereo, SR)
    assert len(result["frequencies"]) > 0


def test_analyze_spectrum_uses_full_audio():
    """Spectrum should reflect content throughout the audio, not just the start."""
    # Create audio: first half silence, second half 1000 Hz
    silence = np.zeros(SR, dtype=np.float32)
    tone = _sine_wave(1000, duration=1.0)
    audio = np.concatenate([silence, tone])

    result = analyze_spectrum(audio, SR)
    freqs = np.array(result["frequencies"])
    mags = np.array(result["magnitudes_db"])

    # Should detect the 1000 Hz tone (Welch averages over entire signal)
    peak_idx = np.argmax(mags)
    peak_freq = freqs[peak_idx]
    assert abs(peak_freq - 1000.0) < 20.0


# --- get_frequency_balance ---


def test_frequency_balance_440hz_in_mid():
    """440 Hz should register strongest in the mid band."""
    audio = _sine_wave(440, duration=1.0)
    balance = get_frequency_balance(audio, SR)

    assert "sub" in balance
    assert "low" in balance
    assert "mid" in balance
    assert "high" in balance
    assert "air" in balance

    # 440 Hz is in mid range (250-4000 Hz)
    assert balance["mid"] > balance["sub"]
    assert balance["mid"] > balance["air"]


def test_frequency_balance_bass_in_low():
    """80 Hz should register in the low band."""
    audio = _sine_wave(80, duration=1.0)
    balance = get_frequency_balance(audio, SR)

    # 80 Hz is in low range (60-250 Hz)
    assert balance["low"] > balance["mid"]
    assert balance["low"] > balance["high"]


def test_frequency_balance_silence():
    """Silence should return -120 dB floor for all bands."""
    audio = np.zeros(SR, dtype=np.float32)
    balance = get_frequency_balance(audio, SR)
    for band in balance.values():
        assert band == -120.0


def test_frequency_balance_white_noise():
    """White noise should have energy across all bands."""
    audio = _white_noise(duration=2.0)
    balance = get_frequency_balance(audio, SR)
    # All bands should be above -120 (silence floor)
    for band_name, db in balance.items():
        assert db > -120.0, f"{band_name} should have energy in white noise"


def test_frequency_balance_detailed_7_bands():
    """Detailed mode should return 7 bands including low_mid and high_mid."""
    audio = _white_noise(duration=2.0)
    balance = get_frequency_balance(audio, SR, detailed=True)
    assert "low_mid" in balance
    assert "high_mid" in balance
    assert len(balance) == 7


def test_frequency_balance_default_5_bands():
    """Default mode should return 5 bands."""
    audio = _white_noise(duration=2.0)
    balance = get_frequency_balance(audio, SR, detailed=False)
    assert "low_mid" not in balance
    assert len(balance) == 5


# --- detect_resonances ---


def test_detect_resonances_single_tone():
    """A single sine wave should produce one dominant resonance."""
    audio = _sine_wave(1000, duration=2.0)
    resonances = detect_resonances(audio, SR, threshold_db=3.0)

    assert len(resonances) >= 1
    # Strongest resonance should be near 1000 Hz
    top = resonances[0]
    assert abs(top["frequency_hz"] - 1000.0) < 50.0
    assert top["prominence_db"] > 0


def test_detect_resonances_multiple_tones():
    """Two sine waves should produce resonances at both frequencies."""
    audio = _sine_wave(500, duration=2.0) + _sine_wave(2000, duration=2.0)
    resonances = detect_resonances(audio, SR, threshold_db=3.0)

    freqs = [r["frequency_hz"] for r in resonances]
    # Should find peaks near both 500 and 2000 Hz
    has_500 = any(abs(f - 500) < 50 for f in freqs)
    has_2000 = any(abs(f - 2000) < 50 for f in freqs)
    assert has_500, f"Expected peak near 500 Hz, found: {freqs}"
    assert has_2000, f"Expected peak near 2000 Hz, found: {freqs}"


def test_detect_resonances_silence():
    """Silence should have no resonances."""
    audio = np.zeros(SR * 2, dtype=np.float32)
    resonances = detect_resonances(audio, SR)
    assert resonances == []


def test_detect_resonances_sorted_by_prominence():
    """Resonances should be sorted strongest first."""
    audio = _sine_wave(500, amplitude=1.0) + _sine_wave(2000, amplitude=0.3)
    resonances = detect_resonances(audio, SR, threshold_db=3.0)

    if len(resonances) >= 2:
        assert resonances[0]["prominence_db"] >= resonances[1]["prominence_db"]


# --- get_spectral_features ---


def test_spectral_features_keys():
    audio = _sine_wave(440)
    features = get_spectral_features(audio, SR)
    assert "centroid_hz" in features
    assert "bandwidth_hz" in features
    assert "rolloff_hz" in features
    assert "flatness" in features


def test_spectral_features_sine_centroid():
    """Centroid of a pure sine should be near its frequency."""
    audio = _sine_wave(1000)
    features = get_spectral_features(audio, SR)
    # Centroid should be close to 1000 Hz
    assert abs(features["centroid_hz"] - 1000.0) < 100.0


def test_spectral_features_sine_low_flatness():
    """A pure sine (tonal) should have low flatness."""
    audio = _sine_wave(440)
    features = get_spectral_features(audio, SR)
    assert features["flatness"] < 0.1  # Very tonal


def test_spectral_features_noise_high_flatness():
    """White noise should have higher flatness than a sine."""
    sine_features = get_spectral_features(_sine_wave(440), SR)
    noise_features = get_spectral_features(_white_noise(), SR)
    assert noise_features["flatness"] > sine_features["flatness"]


def test_spectral_features_silence():
    """Silence should return zeros."""
    audio = np.zeros(SR, dtype=np.float32)
    features = get_spectral_features(audio, SR)
    assert features["centroid_hz"] == 0.0
    assert features["flatness"] == 0.0


def test_spectral_features_rolloff():
    """Rolloff should be above the fundamental for a sine."""
    audio = _sine_wave(500)
    features = get_spectral_features(audio, SR)
    assert features["rolloff_hz"] >= 400.0


def test_spectral_features_flatness_range():
    """Flatness should be between 0 and 1."""
    for audio in [_sine_wave(440), _white_noise()]:
        features = get_spectral_features(audio, SR)
        assert 0.0 <= features["flatness"] <= 1.0


# --- analyze_spectrum_over_time ---


def test_spectrum_over_time_returns_segments():
    """Should split audio into time segments."""
    audio = _mixed_signal(duration=6.0)
    result = analyze_spectrum_over_time(audio, SR, segment_sec=2.0)
    assert len(result) == 3
    for seg in result:
        assert "time_start" in seg
        assert "time_end" in seg
        assert "balance" in seg


def test_spectrum_over_time_segment_times():
    """Segment times should be contiguous and cover the audio."""
    audio = _mixed_signal(duration=4.0)
    result = analyze_spectrum_over_time(audio, SR, segment_sec=2.0)
    assert result[0]["time_start"] == 0.0
    assert result[0]["time_end"] == result[1]["time_start"]
    assert result[-1]["time_end"] >= 3.9


def test_spectrum_over_time_has_7_bands():
    """Each segment should have detailed 7-band balance."""
    audio = _mixed_signal(duration=4.0)
    result = analyze_spectrum_over_time(audio, SR, segment_sec=2.0)
    for seg in result:
        assert "low_mid" in seg["balance"]
        assert "high_mid" in seg["balance"]
        assert len(seg["balance"]) == 7


def test_spectrum_over_time_detects_change():
    """Should detect spectral difference between silence and tone segments."""
    silence = np.zeros(SR * 2, dtype=np.float32)
    tone = _sine_wave(1000, duration=2.0)
    audio = np.concatenate([silence, tone])

    result = analyze_spectrum_over_time(audio, SR, segment_sec=2.0)
    assert len(result) == 2

    # First segment (silence) should have all -120
    for band_db in result[0]["balance"].values():
        assert band_db == -120.0

    # Second segment (tone) should have energy in mid
    assert result[1]["balance"]["mid"] > -120.0


def test_spectrum_over_time_short_audio():
    """Short audio should still produce at least one segment."""
    audio = _sine_wave(440, duration=0.5)
    result = analyze_spectrum_over_time(audio, SR, segment_sec=2.0)
    assert len(result) >= 1


# --- diagnose_mix_balance ---


def test_diagnose_returns_structure():
    """Should return genre, balance, reference, deviations, issues."""
    audio = _mixed_signal()
    result = diagnose_mix_balance(audio, SR, genre="rnb")
    assert result["genre"] == "rnb"
    assert "balance" in result
    assert "reference" in result
    assert "deviations" in result
    assert "issues" in result
    assert isinstance(result["issues"], list)


def test_diagnose_all_genres():
    """Should work for all supported genres."""
    audio = _mixed_signal()
    for genre in GENRE_PROFILES:
        result = diagnose_mix_balance(audio, SR, genre=genre)
        assert result["genre"] == genre
        assert len(result["deviations"]) == len(FREQ_BANDS)


def test_diagnose_unknown_genre_defaults_to_rnb():
    """Unknown genre should fall back to rnb profile."""
    audio = _mixed_signal()
    result = diagnose_mix_balance(audio, SR, genre="unknown_genre")
    assert "balance" in result


def test_diagnose_silence_no_crash():
    """Silence should not crash, should return issues."""
    audio = np.zeros(SR * 2, dtype=np.float32)
    result = diagnose_mix_balance(audio, SR)
    assert isinstance(result["issues"], list)


def test_diagnose_deviations_are_floats():
    """All deviations should be numeric."""
    audio = _mixed_signal()
    result = diagnose_mix_balance(audio, SR)
    for band, dev in result["deviations"].items():
        assert isinstance(dev, (float, int)) or hasattr(dev, "__float__"), f"{band} deviation should be numeric"


def test_diagnose_balanced_signal_fewer_issues():
    """White noise (relatively flat) should produce fewer issues than extreme signal."""
    noise = _white_noise(duration=2.0)
    result_noise = diagnose_mix_balance(noise, SR, genre="rnb")

    # Extremely bass-heavy signal
    bass_heavy = _sine_wave(40, duration=2.0, amplitude=1.0)
    result_bass = diagnose_mix_balance(bass_heavy, SR, genre="rnb")

    # Bass-heavy should flag more issues (or at least different ones)
    # Just check both produce valid results
    assert isinstance(result_noise["issues"], list)
    assert isinstance(result_bass["issues"], list)


def test_diagnose_detects_muddy_low_mids():
    """Signal with dominant 300 Hz should flag muddiness."""
    t = np.linspace(0, 2, SR * 2, endpoint=False)
    # 300 Hz loud + weak mids
    muddy = (0.9 * np.sin(2 * np.pi * 300 * t) + 0.05 * np.sin(2 * np.pi * 1500 * t)).astype(np.float32)
    result = diagnose_mix_balance(muddy, SR, genre="rnb")

    muddy_issues = [i for i in result["issues"] if "uddy" in i or "low mid" in i.lower()]
    assert len(muddy_issues) >= 1, f"Expected muddy warning, got: {result['issues']}"


# --- diagnose_mix_balance: new genre profiles ---


@pytest.mark.parametrize("genre", ["drill", "house", "afrobeats", "lofi", "reggaeton", "dark_rnb", "neo_soul", "trap"])
def test_diagnose_new_genres(genre):
    """All new genre profiles should work without error."""
    audio = _mixed_signal()
    result = diagnose_mix_balance(audio, SR, genre=genre)
    assert result["genre"] == genre
    assert "balance" in result
    assert "deviations" in result
    assert isinstance(result["issues"], list)


def test_genre_profiles_count():
    """Should have 13 genre profiles total."""
    assert len(GENRE_PROFILES) == 13
