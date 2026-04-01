"""Tests for pitch and key detection module."""

import numpy as np

from src.audio_analysis.pitch import (
    CHORD_TEMPLATES,
    SCALE_TEMPLATES,
    _midi_to_note_name,
    detect_chords,
    detect_key,
    detect_scale,
    estimate_tuning,
    track_pitch,
)

SR = 44100


def _sine_wave(freq: float, duration: float = 2.0, sr: int = SR) -> np.ndarray:
    t = np.linspace(0, duration, int(sr * duration), endpoint=False)
    return (0.8 * np.sin(2 * np.pi * freq * t)).astype(np.float32)


def _c_major_chord(duration: float = 2.0) -> np.ndarray:
    """C major chord: C4 + E4 + G4."""
    return (
        _sine_wave(261.63, duration)
        + _sine_wave(329.63, duration)
        + _sine_wave(392.0, duration)
    ) / 3.0


def _a_minor_chord(duration: float = 2.0) -> np.ndarray:
    """A minor chord: A3 + C4 + E4."""
    return (
        _sine_wave(220.0, duration)
        + _sine_wave(261.63, duration)
        + _sine_wave(329.63, duration)
    ) / 3.0


# --- _midi_to_note_name ---


def test_midi_to_note_name_a4():
    assert _midi_to_note_name(69) == "A4"


def test_midi_to_note_name_c4():
    assert _midi_to_note_name(60) == "C4"


def test_midi_to_note_name_c_sharp():
    assert _midi_to_note_name(61) == "C#4"


# --- detect_key ---


def test_detect_key_returns_keys():
    audio = _c_major_chord()
    result = detect_key(audio, SR)
    assert "key" in result
    assert "mode" in result
    assert "confidence" in result


def test_detect_key_has_alternative():
    """Should return an alternative key candidate."""
    audio = _c_major_chord()
    result = detect_key(audio, SR)
    assert "alternative" in result
    assert "key" in result["alternative"]
    assert "mode" in result["alternative"]
    assert "confidence" in result["alternative"]


def test_detect_key_confidence_range():
    audio = _c_major_chord()
    result = detect_key(audio, SR)
    assert 0.0 <= result["confidence"] <= 1.0


def test_detect_key_c_major():
    """C major chord should detect C or related key."""
    audio = _c_major_chord(duration=4.0)
    result = detect_key(audio, SR)
    # Should be C major or closely related (Am, G, etc.)
    assert result["key"] in ["C", "G", "A", "F", "E"], f"Unexpected key: {result['key']}"


def test_detect_key_stereo():
    mono = _c_major_chord()
    stereo = np.column_stack([mono, mono])
    result = detect_key(stereo, SR)
    assert "key" in result


# --- detect_chords ---


def test_detect_chords_returns_list():
    audio = _c_major_chord()
    chords = detect_chords(audio, SR)
    assert isinstance(chords, list)
    assert len(chords) > 0


def test_detect_chords_has_required_fields():
    """Chords should have time_start, time_end, duration, chord_name, confidence."""
    audio = _c_major_chord()
    chords = detect_chords(audio, SR)
    for chord in chords:
        assert "time_start" in chord
        assert "time_end" in chord
        assert "duration" in chord
        assert "chord_name" in chord
        assert "confidence" in chord
        assert chord["time_start"] >= 0.0
        assert chord["duration"] >= 0.0
        assert 0.0 <= chord["confidence"] <= 1.0


def test_detect_chords_times_ascending():
    audio = _c_major_chord(duration=4.0)
    chords = detect_chords(audio, SR)
    for i in range(1, len(chords)):
        assert chords[i]["time_start"] >= chords[i - 1]["time_start"]


def test_detect_chords_segmentation_merges():
    """A static chord should produce a single (or very few) segments, not one per frame."""
    audio = _c_major_chord(duration=4.0)
    chords = detect_chords(audio, SR)
    # A static C major should merge into very few segments
    assert len(chords) <= 5, f"Expected few segments for static chord, got {len(chords)}"


def test_detect_chords_two_chords():
    """Two different chords should produce at least 2 segments."""
    c_maj = _c_major_chord(duration=2.0)
    a_min = _a_minor_chord(duration=2.0)
    audio = np.concatenate([c_maj, a_min])
    chords = detect_chords(audio, SR)
    # Should detect at least 2 different chord names
    names = set(c["chord_name"] for c in chords)
    assert len(names) >= 2, f"Expected >=2 chord types, got {names}"


def test_detect_chords_min_duration():
    """Short chord segments (except the last) should be filtered out."""
    audio = _c_major_chord(duration=4.0)
    chords = detect_chords(audio, SR, min_duration_sec=0.5)
    # All segments except possibly the last should respect min_duration
    for chord in chords[:-1]:
        assert chord["duration"] >= 0.3  # some tolerance below min_duration_sec


# --- detect_scale ---


def test_detect_scale_returns_structure():
    audio = _c_major_chord(duration=4.0)
    result = detect_scale(audio, SR)
    assert "root" in result
    assert "scale_name" in result
    assert "confidence" in result
    assert "notes" in result
    assert "intervals" in result


def test_detect_scale_confidence_range():
    audio = _c_major_chord()
    result = detect_scale(audio, SR)
    assert 0.0 <= result["confidence"] <= 1.0


def test_detect_scale_notes_are_valid():
    """Notes should be valid note names."""
    audio = _c_major_chord(duration=4.0)
    result = detect_scale(audio, SR)
    valid_notes = {"C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"}
    for note in result["notes"]:
        assert note in valid_notes, f"Invalid note: {note}"


def test_detect_scale_c_major_like():
    """C major chord should suggest a scale containing C, E, G."""
    audio = _c_major_chord(duration=4.0)
    result = detect_scale(audio, SR)
    # The detected scale should contain the chord tones
    assert "C" in result["notes"] or result["root"] == "C"


def test_detect_scale_all_templates_valid():
    """All scale templates should have valid intervals."""
    for name, intervals in SCALE_TEMPLATES.items():
        assert all(0 <= i < 12 for i in intervals), f"Invalid intervals in {name}"
        assert intervals[0] == 0, f"Scale {name} should start from root (0)"


def test_detect_scale_silence():
    """Silence should return unknown with zero confidence."""
    audio = np.zeros(SR * 2, dtype=np.float32)
    result = detect_scale(audio, SR)
    assert result["confidence"] == 0.0
    assert result["scale_name"] == "unknown"


# --- chord templates ---


def test_chord_templates_extended():
    """Should have at least 15 chord types including R&B essentials."""
    assert len(CHORD_TEMPLATES) >= 15
    essential = ["m9", "add9", "sus2", "sus4", "dim7", "9", "m7", "maj7"]
    for chord_type in essential:
        assert chord_type in CHORD_TEMPLATES, f"Missing chord type: {chord_type}"


# --- track_pitch ---


def test_track_pitch_440hz():
    """Should detect A4 (440 Hz) pitch."""
    audio = _sine_wave(440.0, duration=2.0)
    pitches = track_pitch(audio, SR)
    assert len(pitches) > 0

    # Most detected pitches should be near 440 Hz / MIDI 69
    freqs = [p["frequency_hz"] for p in pitches]
    median_freq = np.median(freqs)
    assert 420.0 < median_freq < 460.0, f"Expected ~440 Hz, got median {median_freq}"


def test_track_pitch_returns_fields():
    audio = _sine_wave(440.0)
    pitches = track_pitch(audio, SR)
    if len(pitches) > 0:
        p = pitches[0]
        assert "time" in p
        assert "frequency_hz" in p
        assert "midi_note" in p
        assert "note_name" in p


def test_track_pitch_silence():
    """Silence should produce no pitch detections."""
    audio = np.zeros(SR * 2, dtype=np.float32)
    pitches = track_pitch(audio, SR)
    assert len(pitches) == 0


def test_track_pitch_midi_note_correct():
    """440 Hz should map to MIDI 69 (A4)."""
    audio = _sine_wave(440.0, duration=2.0)
    pitches = track_pitch(audio, SR)
    midi_notes = [p["midi_note"] for p in pitches]
    # Most should be 69 (A4)
    assert midi_notes.count(69) > len(midi_notes) * 0.5


# --- estimate_tuning ---


def test_estimate_tuning_a440():
    """A perfectly tuned A440 should have near-zero deviation."""
    audio = _sine_wave(440.0, duration=3.0)
    tuning = estimate_tuning(audio, SR)
    assert isinstance(tuning, float)
    assert abs(tuning) < 20.0, f"Expected near 0 cents, got {tuning}"


def test_estimate_tuning_returns_float():
    audio = _sine_wave(440.0)
    result = estimate_tuning(audio, SR)
    assert isinstance(result, float)
