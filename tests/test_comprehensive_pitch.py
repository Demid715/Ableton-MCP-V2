"""Comprehensive tests for pitch/key/chord/scale detection."""

import numpy as np
import pytest

from src.audio_analysis.pitch import (
    CHORD_TEMPLATES,
    KEY_NAMES,
    MAJOR_PROFILE,
    MINOR_PROFILE,
    SCALE_TEMPLATES,
    _midi_to_note_name,
    detect_chords,
    detect_key,
    detect_scale,
    estimate_tuning,
    track_pitch,
)

SR = 44100


def _sine(freq: float = 440.0, duration: float = 2.0, amp: float = 0.5) -> np.ndarray:
    t = np.linspace(0, duration, int(SR * duration), endpoint=False)
    return (amp * np.sin(2 * np.pi * freq * t)).astype(np.float32)


def _chord_signal(freqs: list[float], duration: float = 3.0, amp: float = 0.3) -> np.ndarray:
    t = np.linspace(0, duration, int(SR * duration), endpoint=False)
    signal = np.zeros_like(t, dtype=np.float32)
    for f in freqs:
        signal += amp * np.sin(2 * np.pi * f * t).astype(np.float32)
    return signal


def _silence(duration: float = 2.0) -> np.ndarray:
    return np.zeros(int(SR * duration), dtype=np.float32)


# --- Constants ---

class TestConstants:
    def test_key_names_count(self):
        assert len(KEY_NAMES) == 12

    def test_key_names_starts_with_c(self):
        assert KEY_NAMES[0] == "C"

    def test_major_profile_length(self):
        assert len(MAJOR_PROFILE) == 12

    def test_minor_profile_length(self):
        assert len(MINOR_PROFILE) == 12

    def test_chord_templates_count(self):
        assert len(CHORD_TEMPLATES) >= 25

    def test_scale_templates_count(self):
        assert len(SCALE_TEMPLATES) >= 17

    def test_all_chord_templates_start_at_zero(self):
        for name, intervals in CHORD_TEMPLATES.items():
            assert intervals[0] == 0, f"Chord {name} should start at 0"

    def test_all_scale_templates_start_at_zero(self):
        for name, intervals in SCALE_TEMPLATES.items():
            assert intervals[0] == 0, f"Scale {name} should start at 0"

    @pytest.mark.parametrize("scale", list(SCALE_TEMPLATES.keys()))
    def test_scale_intervals_sorted(self, scale):
        intervals = SCALE_TEMPLATES[scale]
        assert intervals == sorted(intervals), f"Scale {scale} not sorted"

    def test_has_common_scales(self):
        expected = ["major", "natural_minor", "dorian", "phrygian", "pentatonic_minor", "blues"]
        for s in expected:
            assert s in SCALE_TEMPLATES


# --- _midi_to_note_name ---

class TestMidiToNoteName:
    def test_a4(self):
        assert _midi_to_note_name(69) == "A4"

    def test_c4(self):
        assert _midi_to_note_name(60) == "C4"

    def test_c0(self):
        assert _midi_to_note_name(12) == "C0"

    def test_sharp(self):
        assert _midi_to_note_name(61) == "C#4"


# --- detect_key ---

class TestDetectKey:
    def test_returns_all_keys(self):
        result = detect_key(_sine(440, duration=3.0), SR)
        assert "key" in result
        assert "mode" in result
        assert "confidence" in result
        assert "alternative" in result

    def test_key_is_valid_name(self):
        result = detect_key(_sine(440, duration=3.0), SR)
        assert result["key"] in KEY_NAMES

    def test_mode_is_major_or_minor(self):
        result = detect_key(_sine(440, duration=3.0), SR)
        assert result["mode"] in ("major", "minor")

    def test_confidence_in_range(self):
        result = detect_key(_sine(440, duration=3.0), SR)
        assert 0.0 <= result["confidence"] <= 1.0

    def test_alternative_present(self):
        result = detect_key(_sine(440, duration=3.0), SR)
        alt = result["alternative"]
        assert "key" in alt
        assert "mode" in alt
        assert "confidence" in alt

    def test_stereo_input(self):
        mono = _sine(440, duration=3.0)
        stereo = np.column_stack([mono, mono])
        result = detect_key(stereo, SR)
        assert "key" in result

    def test_c_major_chord(self):
        # C major chord: C4(261.6), E4(329.6), G4(392.0)
        audio = _chord_signal([261.63, 329.63, 392.00], duration=4.0)
        result = detect_key(audio, SR)
        # Should detect C as key (major or minor)
        assert result["key"] in ("C", "G", "A", "E")  # Related keys

    def test_silence_returns_result(self):
        result = detect_key(_silence(3.0), SR)
        assert "key" in result
        assert "confidence" in result


# --- detect_chords ---

class TestDetectChords:
    def test_returns_list(self):
        audio = _chord_signal([261.63, 329.63, 392.00], duration=4.0)
        result = detect_chords(audio, SR)
        assert isinstance(result, list)

    def test_chord_entry_format(self):
        audio = _chord_signal([261.63, 329.63, 392.00], duration=4.0)
        result = detect_chords(audio, SR)
        if len(result) > 0:
            entry = result[0]
            assert "time_start" in entry
            assert "time_end" in entry
            assert "duration" in entry
            assert "chord_name" in entry
            assert "confidence" in entry

    def test_time_progression(self):
        audio = _chord_signal([261.63, 329.63, 392.00], duration=4.0)
        result = detect_chords(audio, SR)
        if len(result) > 1:
            for i in range(1, len(result)):
                assert result[i]["time_start"] >= result[i - 1]["time_start"]

    def test_confidence_in_range(self):
        audio = _chord_signal([261.63, 329.63, 392.00], duration=4.0)
        result = detect_chords(audio, SR)
        for entry in result:
            assert 0.0 <= entry["confidence"] <= 1.0

    def test_silence_returns_result(self):
        result = detect_chords(_silence(3.0), SR)
        assert isinstance(result, list)

    def test_stereo_input(self):
        mono = _chord_signal([261.63, 329.63, 392.00], duration=3.0)
        stereo = np.column_stack([mono, mono])
        result = detect_chords(stereo, SR)
        assert isinstance(result, list)


# --- detect_scale ---

class TestDetectScale:
    def test_returns_all_keys(self):
        audio = _sine(440, duration=3.0)
        result = detect_scale(audio, SR)
        assert "root" in result
        assert "scale_name" in result
        assert "confidence" in result
        assert "notes" in result
        assert "intervals" in result

    def test_root_is_valid(self):
        result = detect_scale(_sine(440, duration=3.0), SR)
        assert result["root"] in KEY_NAMES

    def test_scale_name_in_templates(self):
        result = detect_scale(_sine(440, duration=3.0), SR)
        assert result["scale_name"] in SCALE_TEMPLATES or result["scale_name"] == "unknown"

    def test_confidence_in_range(self):
        result = detect_scale(_sine(440, duration=3.0), SR)
        assert 0.0 <= result["confidence"] <= 1.0

    def test_notes_are_strings(self):
        result = detect_scale(_sine(440, duration=3.0), SR)
        for note in result["notes"]:
            assert isinstance(note, str)

    def test_silence_returns_unknown(self):
        result = detect_scale(_silence(3.0), SR)
        assert result["scale_name"] == "unknown"
        assert result["confidence"] == 0.0

    def test_stereo_input(self):
        mono = _sine(440, duration=3.0)
        stereo = np.column_stack([mono, mono])
        result = detect_scale(stereo, SR)
        assert "root" in result


# --- track_pitch ---

class TestTrackPitch:
    def test_returns_list(self):
        result = track_pitch(_sine(440, duration=2.0), SR)
        assert isinstance(result, list)

    def test_entry_format(self):
        result = track_pitch(_sine(440, duration=2.0), SR)
        if len(result) > 0:
            entry = result[0]
            assert "time" in entry
            assert "frequency_hz" in entry
            assert "midi_note" in entry
            assert "note_name" in entry

    def test_a440_detected(self):
        result = track_pitch(_sine(440, duration=2.0, amp=0.8), SR)
        if len(result) > 0:
            freqs = [e["frequency_hz"] for e in result]
            avg_freq = np.mean(freqs)
            assert 400 < avg_freq < 480, f"Expected ~440Hz, got {avg_freq}"

    def test_silence_empty(self):
        result = track_pitch(_silence(2.0), SR)
        assert len(result) == 0

    def test_times_positive(self):
        result = track_pitch(_sine(440, duration=2.0), SR)
        for entry in result:
            assert entry["time"] >= 0.0

    def test_midi_note_range(self):
        result = track_pitch(_sine(440, duration=2.0), SR)
        for entry in result:
            assert 0 <= entry["midi_note"] <= 127

    def test_stereo_input(self):
        mono = _sine(440, duration=2.0)
        stereo = np.column_stack([mono, mono])
        result = track_pitch(stereo, SR)
        assert isinstance(result, list)

    def test_custom_freq_range(self):
        result = track_pitch(_sine(440, duration=2.0), SR, fmin=100.0, fmax=1000.0)
        assert isinstance(result, list)


# --- estimate_tuning ---

class TestEstimateTuning:
    def test_returns_float(self):
        result = estimate_tuning(_sine(440, duration=2.0), SR)
        assert isinstance(result, float)

    def test_a440_near_zero_cents(self):
        result = estimate_tuning(_sine(440, duration=2.0), SR)
        assert -30 < result < 30  # Should be near 0 cents for A440

    def test_stereo_input(self):
        mono = _sine(440, duration=2.0)
        stereo = np.column_stack([mono, mono])
        result = estimate_tuning(stereo, SR)
        assert isinstance(result, float)

    def test_silence(self):
        result = estimate_tuning(_silence(2.0), SR)
        assert isinstance(result, float)
