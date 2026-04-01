"""Tests for rhythm detection module."""

import numpy as np

from src.audio_analysis.rhythm import detect_beats, detect_onsets, detect_tempo

SR = 44100


def _click_track(bpm: float = 120.0, duration: float = 4.0, sr: int = SR) -> np.ndarray:
    """Generate a synthetic click track at given BPM."""
    total_samples = int(sr * duration)
    audio = np.zeros(total_samples, dtype=np.float32)
    beat_interval = 60.0 / bpm  # seconds per beat
    click_duration = int(sr * 0.01)  # 10ms click

    t = 0.0
    while t < duration:
        start = int(t * sr)
        end = min(start + click_duration, total_samples)
        # Short burst of noise as a click
        audio[start:end] = np.random.default_rng(42).standard_normal(end - start).astype(np.float32) * 0.8
        t += beat_interval

    return audio


def _sine_pulse_track(bpm: float = 120.0, duration: float = 4.0) -> np.ndarray:
    """Generate sine pulses at given BPM — cleaner for onset detection."""
    total_samples = int(SR * duration)
    audio = np.zeros(total_samples, dtype=np.float32)
    beat_interval = 60.0 / bpm
    pulse_len = int(SR * 0.05)  # 50ms pulse

    t = 0.0
    while t < duration:
        start = int(t * SR)
        end = min(start + pulse_len, total_samples)
        n = end - start
        pulse = np.sin(2 * np.pi * 1000 * np.arange(n) / SR).astype(np.float32)
        # Envelope: fade in/out
        envelope = np.hanning(n).astype(np.float32)
        audio[start:end] = pulse * envelope * 0.8
        t += beat_interval

    return audio


# --- detect_tempo ---


def test_detect_tempo_120bpm():
    """Should detect ~120 BPM from a click track."""
    audio = _click_track(bpm=120.0, duration=8.0)
    bpm = detect_tempo(audio, SR)
    assert 110.0 < bpm < 130.0, f"Expected ~120 BPM, got {bpm}"


def test_detect_tempo_returns_float():
    audio = _click_track(bpm=100.0, duration=4.0)
    bpm = detect_tempo(audio, SR)
    assert isinstance(bpm, float)
    assert bpm > 0


def test_detect_tempo_stereo():
    """Should handle stereo input."""
    mono = _click_track(bpm=120.0, duration=4.0)
    stereo = np.column_stack([mono, mono])
    bpm = detect_tempo(stereo, SR)
    assert bpm > 0


# --- detect_beats ---


def test_detect_beats_returns_list():
    audio = _click_track(bpm=120.0, duration=4.0)
    beats = detect_beats(audio, SR)
    assert isinstance(beats, list)
    assert len(beats) > 0


def test_detect_beats_timestamps_ascending():
    audio = _click_track(bpm=120.0, duration=4.0)
    beats = detect_beats(audio, SR)
    for i in range(1, len(beats)):
        assert beats[i] > beats[i - 1]


def test_detect_beats_reasonable_count():
    """4 seconds at 120 BPM → ~8 beats."""
    audio = _click_track(bpm=120.0, duration=4.0)
    beats = detect_beats(audio, SR)
    assert 4 <= len(beats) <= 12, f"Expected ~8 beats, got {len(beats)}"


# --- detect_onsets ---


def test_detect_onsets_returns_list():
    audio = _sine_pulse_track(bpm=120.0, duration=4.0)
    onsets = detect_onsets(audio, SR)
    assert isinstance(onsets, list)
    assert len(onsets) > 0


def test_detect_onsets_timestamps_ascending():
    audio = _sine_pulse_track(bpm=120.0, duration=4.0)
    onsets = detect_onsets(audio, SR)
    for i in range(1, len(onsets)):
        assert onsets[i] > onsets[i - 1]


def test_detect_onsets_silence():
    """Silence should have zero or very few onsets."""
    audio = np.zeros(SR * 2, dtype=np.float32)
    onsets = detect_onsets(audio, SR)
    assert len(onsets) <= 1
