"""Comprehensive tests for MIDI generator module."""

import pytest

from src.ableton_control.midi_generator import (
    CHORD_INTERVALS,
    COMMON_PROGRESSIONS,
    NOTE_MAP,
    SCALE_INTERVALS,
    _build_scale,
    _note_to_midi,
    _parse_chord,
    generate_bass_line,
    generate_chord_progression,
    generate_chord_voicing,
    generate_drum_pattern,
    generate_melody,
    get_progression_chords,
    list_progressions,
)

# --- NOTE_MAP ---

class TestNoteMap:
    def test_c_is_zero(self):
        assert NOTE_MAP["C"] == 0

    def test_all_12_semitones(self):
        vals = set(NOTE_MAP.values())
        assert vals == set(range(12))

    def test_enharmonic_equivalents(self):
        assert NOTE_MAP["C#"] == NOTE_MAP["Db"]
        assert NOTE_MAP["D#"] == NOTE_MAP["Eb"]
        assert NOTE_MAP["F#"] == NOTE_MAP["Gb"]
        assert NOTE_MAP["G#"] == NOTE_MAP["Ab"]
        assert NOTE_MAP["A#"] == NOTE_MAP["Bb"]


# --- SCALE_INTERVALS ---

class TestScaleIntervals:
    def test_major_scale(self):
        assert SCALE_INTERVALS["major"] == [0, 2, 4, 5, 7, 9, 11]

    def test_minor_scale(self):
        assert SCALE_INTERVALS["minor"] == [0, 2, 3, 5, 7, 8, 10]

    def test_all_scales_start_at_zero(self):
        for name, intervals in SCALE_INTERVALS.items():
            assert intervals[0] == 0, f"{name} should start at 0"

    def test_all_scales_within_octave(self):
        for name, intervals in SCALE_INTERVALS.items():
            assert all(0 <= i < 12 for i in intervals), f"{name} has out-of-range interval"

    @pytest.mark.parametrize("scale", list(SCALE_INTERVALS.keys()))
    def test_scale_is_sorted(self, scale):
        assert SCALE_INTERVALS[scale] == sorted(SCALE_INTERVALS[scale])

    def test_has_common_scales(self):
        expected = ["major", "minor", "dorian", "phrygian", "blues", "pentatonic_minor"]
        for s in expected:
            assert s in SCALE_INTERVALS


# --- CHORD_INTERVALS ---

class TestChordIntervals:
    def test_major_triad(self):
        assert CHORD_INTERVALS["maj"] == [0, 4, 7]

    def test_minor_triad(self):
        assert CHORD_INTERVALS["min"] == [0, 3, 7]

    def test_all_start_at_zero(self):
        for name, intervals in CHORD_INTERVALS.items():
            assert intervals[0] == 0, f"{name} should start at 0"

    def test_has_common_chords(self):
        expected = ["maj", "min", "dim", "aug", "maj7", "min7", "dom7", "sus2", "sus4"]
        for c in expected:
            assert c in CHORD_INTERVALS

    @pytest.mark.parametrize("chord", list(CHORD_INTERVALS.keys()))
    def test_chord_is_sorted(self, chord):
        assert CHORD_INTERVALS[chord] == sorted(CHORD_INTERVALS[chord])


# --- _note_to_midi ---

class TestNoteToMidi:
    def test_c4_is_60(self):
        assert _note_to_midi("C", 4) == 60

    def test_a4_is_69(self):
        assert _note_to_midi("A", 4) == 69

    def test_c0_is_12(self):
        assert _note_to_midi("C", 0) == 12

    def test_clamp_high(self):
        assert _note_to_midi("C", 10) == 127

    def test_clamp_low(self):
        assert _note_to_midi("C", -2) == 0

    def test_sharps(self):
        assert _note_to_midi("C#", 4) == 61
        assert _note_to_midi("F#", 4) == 66

    def test_flats(self):
        assert _note_to_midi("Bb", 4) == 70
        assert _note_to_midi("Eb", 4) == 63


# --- _build_scale ---

class TestBuildScale:
    def test_c_minor_starts_at_60(self):
        pitches = _build_scale("C", "minor", 4)
        assert pitches[0] == 60

    def test_spans_two_octaves(self):
        pitches = _build_scale("C", "major", 4)
        assert max(pitches) >= 60 + 12  # At least one octave up

    def test_all_pitches_valid(self):
        pitches = _build_scale("A", "minor", 3)
        for p in pitches:
            assert 0 <= p <= 127

    def test_different_keys_different_pitches(self):
        c_scale = _build_scale("C", "minor", 4)
        d_scale = _build_scale("D", "minor", 4)
        assert c_scale != d_scale

    def test_unknown_scale_defaults_to_minor(self):
        pitches = _build_scale("C", "nonexistent", 4)
        minor = _build_scale("C", "minor", 4)
        assert pitches == minor


# --- _parse_chord ---

class TestParseChord:
    def test_major_triad(self):
        assert _parse_chord("C") == ("C", "maj")

    def test_minor(self):
        assert _parse_chord("Cm") == ("C", "min")

    def test_minor7(self):
        assert _parse_chord("Am7") == ("A", "min7")

    def test_major7(self):
        assert _parse_chord("Cmaj7") == ("C", "maj7")

    def test_dom7(self):
        assert _parse_chord("G7") == ("G", "dom7")

    def test_sharp_root(self):
        root, quality = _parse_chord("F#m7")
        assert root == "F#"
        assert quality == "min7"

    def test_flat_root(self):
        root, quality = _parse_chord("Bbmaj7")
        assert root == "Bb"
        assert quality == "maj7"

    def test_dim(self):
        assert _parse_chord("Bdim") == ("B", "dim")

    def test_aug(self):
        assert _parse_chord("Caug") == ("C", "aug")

    def test_sus2(self):
        assert _parse_chord("Dsus2") == ("D", "sus2")

    def test_sus4(self):
        assert _parse_chord("Esus4") == ("E", "sus4")

    def test_add9(self):
        assert _parse_chord("Cadd9") == ("C", "add9")

    def test_m9(self):
        assert _parse_chord("Dm9") == ("D", "min9")


# --- generate_drum_pattern ---

class TestGenerateDrumPattern:
    @pytest.mark.parametrize("style", ["rnb", "trap", "pop", "drill", "house", "afrobeats", "lofi", "reggaeton"])
    def test_all_styles(self, style):
        notes = generate_drum_pattern(style=style, bars=2)
        assert isinstance(notes, list)
        assert len(notes) > 0

    def test_note_format(self):
        notes = generate_drum_pattern(style="rnb", bars=1)
        for note in notes:
            assert "pitch" in note
            assert "time" in note
            assert "duration" in note
            assert "velocity" in note

    def test_velocity_range(self):
        notes = generate_drum_pattern(style="trap", bars=4)
        for note in notes:
            assert 1 <= note["velocity"] <= 127

    def test_time_progression(self):
        notes = generate_drum_pattern(style="pop", bars=2)
        times = [n["time"] for n in notes]
        assert min(times) >= 0.0
        assert max(times) < 8.0  # 2 bars * 4 beats

    def test_more_bars_more_notes(self):
        short = generate_drum_pattern(bars=1)
        long = generate_drum_pattern(bars=4)
        assert len(long) > len(short)

    def test_unknown_style_defaults_to_rnb(self):
        notes = generate_drum_pattern(style="nonexistent", bars=1)
        rnb = generate_drum_pattern(style="rnb", bars=1, humanize=False)
        # Same pattern count
        assert len(notes) == len(rnb)

    def test_no_humanize(self):
        notes1 = generate_drum_pattern(style="rnb", bars=1, humanize=False)
        notes2 = generate_drum_pattern(style="rnb", bars=1, humanize=False)
        # Without humanize, velocities should be identical
        for n1, n2 in zip(notes1, notes2):
            assert n1["velocity"] == n2["velocity"]

    def test_pitch_values_are_gm_drums(self):
        notes = generate_drum_pattern(style="rnb", bars=1)
        gm_drums = {36, 37, 38, 39, 42, 46, 56}  # Known GM drum pitches
        for note in notes:
            assert note["pitch"] in gm_drums, f"Unexpected drum pitch: {note['pitch']}"


# --- generate_chord_progression ---

class TestGenerateChordProgression:
    def test_returns_list(self):
        notes = generate_chord_progression(
            chords=["Cm7", "Abmaj7", "Eb", "Bb"],
            bars=4, octave=4,
        )
        assert isinstance(notes, list)
        assert len(notes) > 0

    def test_note_format(self):
        notes = generate_chord_progression(
            chords=["C", "G", "Am", "F"], bars=4,
        )
        for note in notes:
            assert "pitch" in note
            assert "time" in note
            assert "duration" in note
            assert "velocity" in note

    def test_pitch_range(self):
        notes = generate_chord_progression(
            chords=["Cm7"], bars=1, octave=4,
        )
        for note in notes:
            assert 0 <= note["pitch"] <= 127

    def test_spread_voicing(self):
        notes = generate_chord_progression(
            chords=["Cm7"], bars=1, style="spread",
        )
        assert len(notes) > 0

    def test_close_voicing(self):
        notes = generate_chord_progression(
            chords=["Cm7"], bars=1, style="close",
        )
        assert len(notes) > 0

    def test_half_rhythm(self):
        notes_whole = generate_chord_progression(
            chords=["C", "G"], bars=2, rhythm="whole",
        )
        notes_half = generate_chord_progression(
            chords=["C", "G"], bars=2, rhythm="half",
        )
        assert len(notes_half) > len(notes_whole)

    def test_voice_leading(self):
        notes = generate_chord_progression(
            chords=["C", "Am", "F", "G"], bars=4, voice_leading=True,
        )
        assert len(notes) > 0


# --- generate_chord ---

class TestGenerateChordVoicing:
    def test_returns_notes(self):
        notes = generate_chord_voicing("Cm7")
        assert isinstance(notes, list)
        assert len(notes) > 0

    def test_all_at_time_zero(self):
        notes = generate_chord_voicing("C")
        for note in notes:
            assert note["time"] == 0.0

    @pytest.mark.parametrize("chord", ["C", "Cm", "G7", "Fmaj7", "Am7", "Bdim", "Dsus2"])
    def test_various_chords(self, chord):
        notes = generate_chord_voicing(chord)
        assert len(notes) >= 3  # At least a triad

    def test_pitch_range(self):
        notes = generate_chord_voicing("Cm7", octave=4)
        for note in notes:
            assert 0 <= note["pitch"] <= 127


# --- generate_bass ---

class TestGenerateBassLine:
    def test_returns_notes(self):
        notes = generate_bass_line(key="C", scale="minor", bars=4)
        assert isinstance(notes, list)
        assert len(notes) > 0

    def test_note_format(self):
        notes = generate_bass_line(key="C", scale="minor", bars=2)
        for note in notes:
            assert "pitch" in note
            assert "time" in note
            assert "duration" in note
            assert "velocity" in note

    def test_low_octave(self):
        notes = generate_bass_line(key="C", scale="minor", octave=2, bars=2)
        for note in notes:
            # Bass notes should be in octave 2-3 range (MIDI 36-59 approx)
            assert note["pitch"] < 72

    def test_rnb_style(self):
        notes = generate_bass_line(style="rnb", bars=2)
        assert len(notes) > 0

    def test_simple_style(self):
        notes = generate_bass_line(style="simple", bars=2)
        assert len(notes) > 0

    def test_with_chord_progression(self):
        notes = generate_bass_line(
            key="C", scale="minor",
            chord_progression=["Cm", "Ab", "Eb", "Bb"],
            bars=4,
        )
        assert len(notes) > 0


# --- generate_melody ---

class TestGenerateMelody:
    def test_returns_notes(self):
        notes = generate_melody(key="C", scale="minor", bars=4)
        assert isinstance(notes, list)
        assert len(notes) > 0

    def test_note_format(self):
        notes = generate_melody(bars=2)
        for note in notes:
            assert "pitch" in note
            assert "time" in note
            assert "duration" in note
            assert "velocity" in note

    def test_pitch_range(self):
        notes = generate_melody(octave=5, bars=2)
        for note in notes:
            assert 0 <= note["pitch"] <= 127

    @pytest.mark.parametrize("contour", ["arch", "descending", "ascending", "wave", "flat"])
    def test_all_contours(self, contour):
        notes = generate_melody(contour=contour, bars=2)
        assert len(notes) > 0

    def test_rnb_style(self):
        notes = generate_melody(style="rnb", bars=2)
        assert len(notes) > 0

    def test_simple_style(self):
        notes = generate_melody(style="simple", bars=2)
        assert len(notes) > 0

    def test_time_within_bars(self):
        bars = 4
        notes = generate_melody(bars=bars)
        for note in notes:
            assert 0.0 <= note["time"] < bars * 4.0 + 1.0  # Some tolerance

    def test_velocity_range(self):
        notes = generate_melody(bars=4)
        for note in notes:
            assert 1 <= note["velocity"] <= 127


# --- get_progression_chords ---

class TestGetProgressionChords:
    def test_returns_list(self):
        result = get_progression_chords("C", "pop_4chord")
        assert isinstance(result, list)
        assert len(result) > 0

    def test_unknown_progression_empty(self):
        result = get_progression_chords("C", "nonexistent")
        assert result == []

    @pytest.mark.parametrize("progression", list(COMMON_PROGRESSIONS.keys()))
    def test_all_progressions(self, progression):
        result = get_progression_chords("C", progression)
        assert isinstance(result, list)
        assert len(result) > 0

    def test_different_keys(self):
        c_chords = get_progression_chords("C", "pop_4chord")
        g_chords = get_progression_chords("G", "pop_4chord")
        assert c_chords != g_chords

    def test_result_strings(self):
        result = get_progression_chords("C", "trap_dark")
        for chord in result:
            assert isinstance(chord, str)


# --- list_progressions ---

class TestListProgressions:
    def test_returns_list(self):
        result = list_progressions()
        assert isinstance(result, list)
        assert len(result) > 0

    def test_entry_format(self):
        result = list_progressions()
        for entry in result:
            assert "key" in entry
            assert "name" in entry
            assert "description" in entry

    def test_count_matches_common_progressions(self):
        result = list_progressions()
        assert len(result) == len(COMMON_PROGRESSIONS)


# --- COMMON_PROGRESSIONS ---

class TestCommonProgressions:
    def test_has_expected_progressions(self):
        expected = [
            "i_VI_III_VII", "pop_4chord", "trap_dark", "blues_12bar",
            "backdoor", "turnaround", "neo_soul_dorian",
        ]
        for prog in expected:
            assert prog in COMMON_PROGRESSIONS

    @pytest.mark.parametrize("name", list(COMMON_PROGRESSIONS.keys()))
    def test_progression_has_description(self, name):
        assert "description" in COMMON_PROGRESSIONS[name]

    @pytest.mark.parametrize("name", list(COMMON_PROGRESSIONS.keys()))
    def test_progression_has_name(self, name):
        assert "name" in COMMON_PROGRESSIONS[name]
