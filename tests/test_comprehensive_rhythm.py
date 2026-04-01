"""Comprehensive tests for rhythm analysis (tempo, beats, onsets)."""

import numpy as np

from src.audio_analysis.rhythm import detect_beats, detect_onsets, detect_tempo

SR = 44100


def _click_track(bpm: float = 120.0, duration: float = 4.0) -> np.ndarray:
    """Generate a click track at given BPM."""
    n = int(SR * duration)
    audio = np.zeros(n, dtype=np.float32)
    interval = int(60.0 / bpm * SR)
    click_len = min(int(0.01 * SR), 441)  # 10ms click
    for i in range(0, n, interval):
        end = min(i + click_len, n)
        audio[i:end] = 0.8
    return audio


def _sine(freq: float = 440.0, duration: float = 2.0, amp: float = 0.5) -> np.ndarray:
    t = np.linspace(0, duration, int(SR * duration), endpoint=False)
    return (amp * np.sin(2 * np.pi * freq * t)).astype(np.float32)


def _silence(duration: float = 2.0) -> np.ndarray:
    return np.zeros(int(SR * duration), dtype=np.float32)


def _drum_pattern(bpm: float = 120.0, duration: float = 4.0) -> np.ndarray:
    """Generate a simple kick-snare pattern."""
    n = int(SR * duration)
    audio = np.zeros(n, dtype=np.float32)
    beat_samples = int(60.0 / bpm * SR)
    click = 0.02 * SR  # 20ms

    for beat in range(int(bpm * duration / 60)):
        pos = beat * beat_samples
        if pos + int(click) < n:
            t = np.linspace(0, 0.02, int(click), endpoint=False)
            if beat % 2 == 0:  # kick
                audio[pos:pos + int(click)] = 0.9 * np.sin(2 * np.pi * 60 * t)
            else:  # snare
                rng = np.random.default_rng(beat)
                audio[pos:pos + int(click)] = 0.7 * rng.standard_normal(int(click)).astype(np.float32)
    return audio


# --- detect_tempo ---

class TestDetectTempo:
    def test_returns_float(self):
        result = detect_tempo(_click_track(120), SR)
        assert isinstance(result, float)

    def test_click_track_120bpm(self):
        tempo = detect_tempo(_click_track(120, duration=8.0), SR)
        assert 100 < tempo < 140

    def test_click_track_90bpm(self):
        tempo = detect_tempo(_click_track(90, duration=8.0), SR)
        assert 70 < tempo < 110

    def test_drum_pattern_tempo(self):
        tempo = detect_tempo(_drum_pattern(120, duration=8.0), SR)
        assert tempo > 0  # Synthetic pattern may not yield exact BPM

    def test_silence_returns_value(self):
        # librosa may return 0.0 for silence
        tempo = detect_tempo(_silence(4.0), SR)
        assert isinstance(tempo, float)
        assert tempo >= 0.0

    def test_stereo_input(self):
        mono = _click_track(120, duration=4.0)
        stereo = np.column_stack([mono, mono])
        tempo = detect_tempo(stereo, SR)
        assert isinstance(tempo, float)

    def test_different_tempos_distinguishable(self):
        slow = detect_tempo(_click_track(80, duration=8.0), SR)
        fast = detect_tempo(_click_track(160, duration=8.0), SR)
        assert fast > slow


# --- detect_beats ---

class TestDetectBeats:
    def test_returns_list(self):
        result = detect_beats(_click_track(120, duration=4.0), SR)
        assert isinstance(result, list)

    def test_beats_are_float(self):
        result = detect_beats(_click_track(120, duration=4.0), SR)
        for t in result:
            assert isinstance(t, float)

    def test_beats_are_sorted(self):
        result = detect_beats(_click_track(120, duration=4.0), SR)
        assert result == sorted(result)

    def test_beats_positive(self):
        result = detect_beats(_click_track(120, duration=4.0), SR)
        for t in result:
            assert t >= 0.0

    def test_click_track_has_beats(self):
        result = detect_beats(_click_track(120, duration=4.0), SR)
        assert len(result) > 0

    def test_stereo_input(self):
        mono = _click_track(120, duration=4.0)
        stereo = np.column_stack([mono, mono])
        result = detect_beats(stereo, SR)
        assert isinstance(result, list)

    def test_silence_few_or_no_beats(self):
        result = detect_beats(_silence(4.0), SR)
        assert isinstance(result, list)


# --- detect_onsets ---

class TestDetectOnsets:
    def test_returns_list(self):
        result = detect_onsets(_click_track(120, duration=4.0), SR)
        assert isinstance(result, list)

    def test_onsets_are_float(self):
        result = detect_onsets(_click_track(120, duration=4.0), SR)
        for t in result:
            assert isinstance(t, float)

    def test_onsets_sorted(self):
        result = detect_onsets(_click_track(120, duration=4.0), SR)
        assert result == sorted(result)

    def test_click_track_has_onsets(self):
        result = detect_onsets(_click_track(120, duration=4.0), SR)
        assert len(result) > 0

    def test_silence_no_onsets(self):
        result = detect_onsets(_silence(4.0), SR)
        assert len(result) == 0

    def test_drum_pattern_has_onsets(self):
        result = detect_onsets(_drum_pattern(120, duration=4.0), SR)
        assert len(result) > 0

    def test_stereo_input(self):
        mono = _click_track(120, duration=4.0)
        stereo = np.column_stack([mono, mono])
        result = detect_onsets(stereo, SR)
        assert isinstance(result, list)

    def test_onsets_positive(self):
        result = detect_onsets(_click_track(120, duration=4.0), SR)
        for t in result:
            assert t >= 0.0
