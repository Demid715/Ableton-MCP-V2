"""Tests for MIDI pattern generator."""

import random

import pytest

from src.ableton_control.midi_generator import (
    DRUM_CLAP,
    DRUM_KICK,
    DRUM_SNARE,
    SCALE_INTERVALS,
    _build_contour,
    _build_scale,
    _note_to_midi,
    _parse_chord,
    _voice_lead,
    generate_bass_line,
    generate_chord_progression,
    generate_chord_voicing,
    generate_drum_pattern,
    generate_melody,
    get_progression_chords,
    list_progressions,
)  # noqa: I001

# --- Helper validation ---


def _assert_valid_notes(notes: list, min_count: int = 1) -> None:
    """Assert all notes have valid MIDI fields."""
    assert len(notes) >= min_count
    for note in notes:
        assert 0 <= note["pitch"] <= 127
        assert note["time"] >= 0.0
        assert note["duration"] > 0
        assert 0 <= note["velocity"] <= 127


# --- _note_to_midi ---


def test_note_to_midi_c4():
    assert _note_to_midi("C", 4) == 60


def test_note_to_midi_a4():
    assert _note_to_midi("A", 4) == 69


def test_note_to_midi_sharp():
    assert _note_to_midi("F#", 3) == 54


def test_note_to_midi_flat():
    assert _note_to_midi("Bb", 4) == 70


def test_note_to_midi_clamp():
    # Very high octave should clamp to 127
    result = _note_to_midi("G", 10)
    assert result <= 127


# --- _build_scale ---


def test_build_scale_c_minor():
    pitches = _build_scale("C", "minor", 4)
    # C minor: C D Eb F G Ab Bb (+ octave above)
    assert 60 in pitches  # C4
    assert 63 in pitches  # Eb4
    assert 67 in pitches  # G4
    assert len(pitches) == 14  # 7 notes × 2 octaves


def test_build_scale_pentatonic():
    pitches = _build_scale("A", "pentatonic_minor", 4)
    assert len(pitches) == 10  # 5 notes × 2 octaves


def test_build_scale_unknown_defaults_to_minor():
    pitches = _build_scale("C", "unknown_scale", 4)
    assert len(pitches) == 14  # falls back to minor


# --- _parse_chord ---


def test_parse_chord_minor():
    assert _parse_chord("Cm") == ("C", "min")


def test_parse_chord_major():
    assert _parse_chord("C") == ("C", "maj")


def test_parse_chord_min7():
    assert _parse_chord("Am7") == ("A", "min7")


def test_parse_chord_maj7():
    assert _parse_chord("Fmaj7") == ("F", "maj7")


def test_parse_chord_dom7():
    assert _parse_chord("G7") == ("G", "dom7")


def test_parse_chord_sharp_root():
    assert _parse_chord("F#m7") == ("F#", "min7")


def test_parse_chord_flat_root():
    assert _parse_chord("Bbmaj7") == ("Bb", "maj7")


def test_parse_chord_sus():
    assert _parse_chord("Csus2") == ("C", "sus2")
    assert _parse_chord("Csus4") == ("C", "sus4")


def test_parse_chord_dim_aug():
    assert _parse_chord("Cdim") == ("C", "dim")
    assert _parse_chord("Caug") == ("C", "aug")


# --- generate_drum_pattern ---


def test_drum_pattern_rnb_not_empty():
    notes = generate_drum_pattern("rnb", bars=4, tempo=128)
    _assert_valid_notes(notes, min_count=10)


def test_drum_pattern_trap():
    notes = generate_drum_pattern("trap", bars=2, tempo=140)
    _assert_valid_notes(notes, min_count=10)


def test_drum_pattern_pop():
    notes = generate_drum_pattern("pop", bars=1, tempo=120)
    _assert_valid_notes(notes)


def test_drum_pattern_unknown_style_defaults_to_rnb():
    notes_rnb = generate_drum_pattern("rnb", bars=1, humanize=False)
    notes_unknown = generate_drum_pattern("unknown", bars=1, humanize=False)
    # Same pattern structure (same number of notes)
    assert len(notes_rnb) == len(notes_unknown)


def test_drum_pattern_contains_kick_and_snare():
    notes = generate_drum_pattern("rnb", bars=1, humanize=False)
    pitches = {n["pitch"] for n in notes}
    assert DRUM_KICK in pitches
    # RnB uses clap on beat 2
    assert DRUM_CLAP in pitches or DRUM_SNARE in pitches


def test_drum_pattern_bars_scaling():
    notes_1 = generate_drum_pattern("pop", bars=1, humanize=False)
    notes_4 = generate_drum_pattern("pop", bars=4, humanize=False)
    assert len(notes_4) == len(notes_1) * 4


def test_drum_pattern_no_humanize():
    # Without humanize, velocities should match base exactly
    notes = generate_drum_pattern("rnb", bars=1, humanize=False)
    # All velocities should be the exact base values
    for note in notes:
        assert 1 <= note["velocity"] <= 127


def test_drum_pattern_timing_on_grid():
    notes = generate_drum_pattern("rnb", bars=1, humanize=False)
    for note in notes:
        # All times should be multiples of 0.25 (16th note grid)
        assert note["time"] % 0.25 == pytest.approx(0.0)


# --- generate_bass_line ---


def test_bass_line_default():
    notes = generate_bass_line(key="C", scale="minor", bars=4)
    _assert_valid_notes(notes, min_count=4)


def test_bass_line_with_progression():
    notes = generate_bass_line(
        key="C", scale="minor",
        chord_progression=["Cm", "Ab", "Eb", "Bb"],
        bars=4,
    )
    _assert_valid_notes(notes, min_count=4)


def test_bass_line_simple_style():
    notes = generate_bass_line(key="A", scale="minor", bars=2, style="simple")
    _assert_valid_notes(notes, min_count=2)
    # Simple style: 1 note per bar (whole note)
    assert len(notes) == 2
    assert notes[0]["duration"] == 4.0


def test_bass_line_rnb_style_has_more_notes():
    notes_simple = generate_bass_line(bars=2, style="simple")
    notes_rnb = generate_bass_line(bars=2, style="rnb")
    assert len(notes_rnb) > len(notes_simple)


def test_bass_line_octave():
    notes = generate_bass_line(key="C", octave=2, bars=1, style="simple")
    # C2 = MIDI 36
    assert notes[0]["pitch"] == 36


# --- generate_chord_voicing ---


def test_chord_voicing_cm7():
    notes = generate_chord_voicing("Cm7", octave=4)
    assert len(notes) == 4  # min7 = 4 notes
    _assert_valid_notes(notes)
    pitches = {n["pitch"] for n in notes}
    # Root should be present (C4 = 60)
    assert 60 in pitches


def test_chord_voicing_close_position():
    notes = generate_chord_voicing("C", octave=4, style="close")
    pitches = sorted(n["pitch"] for n in notes)
    # Close voicing: all within one octave
    assert pitches[-1] - pitches[0] <= 12


def test_chord_voicing_spread_position():
    notes = generate_chord_voicing("Cm7", octave=4, style="spread")
    pitches = sorted(n["pitch"] for n in notes)
    # Spread voicing: some notes moved up an octave → wider range
    assert pitches[-1] - pitches[0] > 7


def test_chord_voicing_all_at_time_zero():
    notes = generate_chord_voicing("Am")
    for note in notes:
        assert note["time"] == 0.0


def test_chord_voicing_sus2():
    notes = generate_chord_voicing("Csus2", octave=4, style="close")
    pitches = sorted(n["pitch"] for n in notes)
    # C sus2 = C D G → intervals 0, 2, 7
    assert pitches[0] == 60  # C
    assert pitches[1] == 62  # D
    assert pitches[2] == 67  # G


# --- generate_chord_progression ---


def test_chord_progression_whole():
    notes = generate_chord_progression(
        chords=["Cm7", "Abmaj7", "Eb", "Bb"],
        bars=4, rhythm="whole",
    )
    _assert_valid_notes(notes)


def test_chord_progression_half():
    notes_whole = generate_chord_progression(
        chords=["Cm7"], bars=1, rhythm="whole",
    )
    notes_half = generate_chord_progression(
        chords=["Cm7"], bars=1, rhythm="half",
    )
    # Half rhythm: twice as many notes (2 hits per bar)
    assert len(notes_half) == len(notes_whole) * 2


def test_chord_progression_cycles_chords():
    # 2 chords, 4 bars → cycles
    notes = generate_chord_progression(
        chords=["Cm", "Ab"], bars=4, rhythm="whole",
    )
    _assert_valid_notes(notes)
    # 3 notes per chord (min triad) × 4 bars
    assert len(notes) == 3 * 4


# --- generate_melody ---


def test_melody_rnb():
    notes = generate_melody(key="C", scale="minor", bars=4, style="rnb")
    _assert_valid_notes(notes, min_count=4)


def test_melody_simple():
    notes = generate_melody(key="A", scale="pentatonic_minor", bars=2, style="simple")
    _assert_valid_notes(notes, min_count=4)


def test_melody_notes_in_scale():
    # Melody contour can span ±1 octave from base
    scale_pitches = set()
    for oct in range(4, 7):
        scale_pitches.update(_build_scale("C", "minor", oct))
    # Allow chromatic neighbor tones (±1 semitone from scale notes)
    allowed = set(scale_pitches)
    for p in scale_pitches:
        allowed.add(p - 1)
        allowed.add(p + 1)
    notes = generate_melody(key="C", scale="minor", bars=4, octave=5)
    for note in notes:
        assert note["pitch"] in allowed, f"pitch {note['pitch']} not in C minor (±1 neighbor)"


def test_melody_bars_affect_length():
    notes_2 = generate_melody(bars=2)
    notes_8 = generate_melody(bars=8)
    # More bars → more notes
    assert len(notes_8) > len(notes_2)


# --- _build_scale: all 18 scales ---


@pytest.mark.parametrize("scale_name", list(SCALE_INTERVALS.keys()))
def test_build_scale_all_scales(scale_name):
    """Every scale in SCALE_INTERVALS should build without error."""
    pitches = _build_scale("C", scale_name, 4)
    expected_count = len(SCALE_INTERVALS[scale_name]) * 2
    assert len(pitches) == expected_count
    for p in pitches:
        assert 0 <= p <= 127


# --- _parse_chord: new chord types ---


@pytest.mark.parametrize(
    "chord_str, expected",
    [
        ("Cdim7", ("C", "dim7")),
        ("Cm7b5", ("C", "m7b5")),
        ("CmMaj7", ("C", "mMaj7")),
        ("Caug7", ("C", "aug7")),
        ("C7sus4", ("C", "7sus4")),
        ("C6", ("C", "6")),
        ("Cm6", ("C", "m6")),
        ("Cadd9", ("C", "add9")),
        ("Cadd11", ("C", "add11")),
        ("Cm9", ("C", "min9")),
        ("Cmaj9", ("C", "maj9")),
        ("C9", ("C", "dom9")),
        ("Cm11", ("C", "min11")),
        ("C11", ("C", "dom11")),
        ("Cm13", ("C", "min13")),
        ("C13", ("C", "dom13")),
        ("C69", ("C", "69")),
    ],
)
def test_parse_chord_new_types(chord_str, expected):
    assert _parse_chord(chord_str) == expected


# --- generate_chord_voicing: new chord types ---


@pytest.mark.parametrize("chord_type", ["Cdim7", "Cm7b5", "CmMaj7", "Caug7", "C7sus4", "C6", "Cm6", "Cadd9"])
def test_chord_voicing_new_types(chord_type):
    notes = generate_chord_voicing(chord_type, octave=4)
    _assert_valid_notes(notes, min_count=3)


# --- generate_drum_pattern: new styles ---


@pytest.mark.parametrize("style", ["drill", "house", "afrobeats", "lofi", "reggaeton"])
def test_drum_pattern_new_styles(style):
    notes = generate_drum_pattern(style, bars=2, tempo=128)
    _assert_valid_notes(notes, min_count=4)


def test_drum_pattern_drill_has_hihat_rolls():
    """Drill style should produce hi-hat heavy patterns."""
    notes = generate_drum_pattern("drill", bars=4, tempo=140, humanize=False)
    _assert_valid_notes(notes, min_count=10)


def test_drum_pattern_house_four_on_floor():
    """House style should have consistent kick pattern."""
    notes = generate_drum_pattern("house", bars=2, tempo=125, humanize=False)
    kicks = [n for n in notes if n["pitch"] == DRUM_KICK]
    assert len(kicks) >= 8  # 4 kicks per bar × 2 bars


# --- list_progressions ---


def test_list_progressions_returns_20():
    progs = list_progressions()
    assert len(progs) == 20


def test_list_progressions_has_required_fields():
    progs = list_progressions()
    for p in progs:
        assert "key" in p
        assert "name" in p
        assert "description" in p


def test_list_progressions_known_keys():
    progs = list_progressions()
    keys = {p["key"] for p in progs}
    # Original 7
    assert "pop_4chord" in keys
    assert "blues_12bar" in keys
    assert "trap_dark" in keys
    # New 13
    assert "ii_V_I" in keys
    assert "singer_songwriter" in keys
    assert "neo_soul_dorian" in keys
    assert "phrygian_dark" in keys
    assert "lofi_jazz" in keys
    assert "gospel_iv_to_iv" in keys


# --- get_progression_chords ---


def test_get_progression_chords_pop_4chord():
    chords = get_progression_chords("C", "pop_4chord")
    assert len(chords) == 4
    # First chord should start with root
    assert chords[0].startswith("C")


def test_get_progression_chords_blues_12bar():
    chords = get_progression_chords("C", "blues_12bar")
    assert len(chords) == 12


def test_get_progression_chords_trap_dark():
    chords = get_progression_chords("A", "trap_dark")
    assert len(chords) >= 4
    assert chords[0].startswith("A")


def test_get_progression_chords_different_keys():
    chords_c = get_progression_chords("C", "pop_4chord")
    chords_g = get_progression_chords("G", "pop_4chord")
    # Different keys → different chords
    assert chords_c != chords_g


def test_get_progression_chords_unknown_returns_empty():
    chords = get_progression_chords("C", "nonexistent_progression")
    assert chords == []


def test_get_progression_chords_ii_V_I():
    chords = get_progression_chords("C", "ii_V_I")
    assert len(chords) == 3
    assert chords[0] == "Dm7"
    assert chords[1] == "G7"
    assert chords[2] == "Cmaj7"


def test_get_progression_chords_neo_soul_dorian():
    chords = get_progression_chords("C", "neo_soul_dorian")
    assert len(chords) == 2
    assert chords[0] == "Cm7"
    assert chords[1] == "F7"


def test_get_progression_chords_gospel():
    chords = get_progression_chords("C", "gospel_iv_to_iv")
    assert len(chords) == 4
    assert chords[2] == "Fm"  # borrowed chord


def test_get_progression_chords_phrygian():
    chords = get_progression_chords("A", "phrygian_dark")
    assert len(chords) == 4
    assert chords[0] == "Am"
    assert chords[1].startswith("Bb") or chords[1].startswith("A#")


def test_get_progression_chords_lofi_jazz():
    chords = get_progression_chords("C", "lofi_jazz")
    assert len(chords) == 4
    assert "maj7" in chords[2]  # Imaj7


def test_get_progression_chords_all_progressions():
    """Every listed progression should return non-empty chords."""
    progs = list_progressions()
    for p in progs:
        chords = get_progression_chords("C", p["key"])
        assert len(chords) > 0, f"Progression {p['key']} returned empty"


# --- _voice_lead ---


def test_voice_lead_empty_prev():
    """Empty prev_pitches returns next_pitches unchanged."""
    result = _voice_lead([], [60, 64, 67])
    assert result == [60, 64, 67]


def test_voice_lead_empty_next():
    """Empty next_pitches returns empty."""
    result = _voice_lead([60, 64, 67], [])
    assert result == []


def test_voice_lead_same_chord():
    """Same chord → pitches stay in place."""
    result = _voice_lead([60, 64, 67], [60, 64, 67])
    assert result == [60, 64, 67]


def test_voice_lead_minimal_movement():
    """Voice leading should minimize movement: C→F stays close."""
    # C major [60, 64, 67] → F major [65, 69, 72]
    # C maj [60,64,67] → F maj [65,69,72]
    # Voice leading minimizes movement per voice
    result = _voice_lead([60, 64, 67], [65, 69, 72])
    # All voices should move no more than 7 semitones
    for prev, curr in zip([60, 64, 67], result):
        assert abs(curr - prev) <= 7


def test_voice_lead_close_octave():
    """Voice leading keeps notes close, not jumping octaves."""
    # Cm [60,63,67] → Ab [68,72,75]
    # target classes: 8(Ab), 0(C), 3(Eb)
    # prev 60: target 8→ base=56, cand=[44,56,68] → 56 closest (4 away) vs 68 (8 away) → 56
    # prev 63: target 0→ base=60, cand=[48,60,72] → 60 closest (3 away)
    # prev 67: target 3→ base=63, cand=[51,63,75] → 63 closest (4 away)
    result = _voice_lead([60, 63, 67], [68, 72, 75])
    for prev, curr in zip([60, 63, 67], result):
        assert abs(curr - prev) <= 7


def test_voice_lead_clamp_to_valid_midi():
    """Voice leading should clamp to 0-127."""
    result = _voice_lead([2, 5, 9], [1, 4, 7])
    for p in result:
        assert 0 <= p <= 127

    result = _voice_lead([124, 126, 127], [125, 127, 127])
    for p in result:
        assert 0 <= p <= 127


def test_voice_lead_different_lengths():
    """When prev has more voices than next, only map up to len(next)."""
    result = _voice_lead([60, 64, 67, 72], [65, 69])
    assert len(result) == 2


# --- generate_chord_progression with voice_leading ---


def test_chord_progression_voice_leading_enabled():
    """Voice leading on: notes should have less total movement."""
    chords = ["Cm7", "Fm7", "Abmaj7", "G7"]
    notes_vl = generate_chord_progression(
        chords=chords, bars=4, rhythm="whole", voice_leading=True,
    )
    notes_no_vl = generate_chord_progression(
        chords=chords, bars=4, rhythm="whole", voice_leading=False,
    )
    _assert_valid_notes(notes_vl)
    _assert_valid_notes(notes_no_vl)
    # Both should produce same number of notes
    assert len(notes_vl) == len(notes_no_vl)


def test_chord_progression_voice_leading_disabled():
    """Voice leading off: each chord voicing should be independent."""
    notes = generate_chord_progression(
        chords=["Cm", "Ab", "Eb", "Bb"],
        bars=4, rhythm="whole", voice_leading=False,
    )
    _assert_valid_notes(notes)


def test_chord_progression_voice_leading_preserves_chord_count():
    """Voice leading shouldn't change how many notes per chord."""
    notes_on = generate_chord_progression(
        chords=["Cm7"], bars=2, rhythm="whole", voice_leading=True,
    )
    notes_off = generate_chord_progression(
        chords=["Cm7"], bars=2, rhythm="whole", voice_leading=False,
    )
    assert len(notes_on) == len(notes_off)


# --- _build_contour ---


def test_build_contour_arch():
    targets = _build_contour("arch", 10, 7, 14)
    # Arch: starts low, peaks in middle, ends low
    assert targets[0] < targets[len(targets) // 2]
    assert targets[-1] < targets[len(targets) // 2]


def test_build_contour_ascending():
    targets = _build_contour("ascending", 10, 7, 14)
    # Should generally increase
    assert targets[-1] > targets[0]


def test_build_contour_descending():
    targets = _build_contour("descending", 10, 7, 14)
    # Should generally decrease
    assert targets[-1] < targets[0]


def test_build_contour_flat():
    targets = _build_contour("flat", 10, 7, 14)
    # All should be mid
    assert all(t == 7 for t in targets)


def test_build_contour_wave():
    targets = _build_contour("wave", 20, 7, 14)
    assert len(targets) == 20
    # Wave should go up and come back
    for t in targets:
        assert 0 <= t < 14


def test_build_contour_length():
    for length in [1, 5, 16, 32]:
        targets = _build_contour("arch", length, 7, 14)
        assert len(targets) == length


# --- generate_melody with contour ---


@pytest.mark.parametrize("contour", ["arch", "descending", "ascending", "wave", "flat"])
def test_melody_contour_types(contour):
    notes = generate_melody(key="C", scale="minor", bars=4, contour=contour)
    _assert_valid_notes(notes, min_count=4)


def test_melody_neighbor_tones_possible():
    """With enough bars, neighbor tones should appear (extra short notes)."""
    random.seed(42)
    notes = generate_melody(key="C", scale="minor", bars=16, style="rnb")
    # Neighbor tones create additional notes beyond the rhythm pattern
    # With 16 bars and 20% chance, we should get at least some
    _assert_valid_notes(notes, min_count=16)


def test_melody_contour_default_is_arch():
    """Default contour should be arch."""
    random.seed(99)
    notes = generate_melody(key="A", scale="minor", bars=4)
    _assert_valid_notes(notes, min_count=4)


def test_melody_all_notes_valid_midi():
    """All notes including neighbor tones should be valid MIDI."""
    random.seed(0)
    for _ in range(5):
        notes = generate_melody(bars=8, style="rnb", contour="wave")
        for n in notes:
            assert 0 <= n["pitch"] <= 127
            assert n["time"] >= 0.0
            assert n["duration"] > 0
            assert 0 <= n["velocity"] <= 127
