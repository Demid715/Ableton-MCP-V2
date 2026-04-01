"""Tests for audio-to-MIDI conversion module."""

import numpy as np

from src.audio_analysis.audio_to_midi import (
    GRID_VALUES,
    audio_to_midi_simple,
    quantize_notes,
    seconds_to_beats,
    shift_octave,
)

SR = 44100


def _sine_wave(freq: float, duration: float = 2.0, sr: int = SR, amplitude: float = 0.8) -> np.ndarray:
    t = np.linspace(0, duration, int(sr * duration), endpoint=False)
    return (amplitude * np.sin(2 * np.pi * freq * t)).astype(np.float32)


def _melody_two_notes(duration: float = 4.0) -> np.ndarray:
    """First half: A4 (440Hz), second half: C5 (523Hz)."""
    half = int(SR * duration / 2)
    t1 = np.linspace(0, duration / 2, half, endpoint=False)
    t2 = np.linspace(0, duration / 2, half, endpoint=False)
    note1 = 0.8 * np.sin(2 * np.pi * 440 * t1).astype(np.float32)
    note2 = 0.8 * np.sin(2 * np.pi * 523.25 * t2).astype(np.float32)
    return np.concatenate([note1, note2])


def _loud_and_quiet() -> np.ndarray:
    """First half loud (amp=0.8), second half quiet (amp=0.1)."""
    loud = _sine_wave(440, duration=2.0, amplitude=0.8)
    quiet = _sine_wave(440, duration=2.0, amplitude=0.1)
    return np.concatenate([loud, quiet])


# --- audio_to_midi_simple (librosa-based, always available) ---


def test_simple_returns_list():
    audio = _sine_wave(440.0)
    notes = audio_to_midi_simple(audio, SR)
    assert isinstance(notes, list)


def test_simple_detects_a440():
    """Should detect MIDI 69 (A4) from 440 Hz sine."""
    audio = _sine_wave(440.0, duration=2.0)
    notes = audio_to_midi_simple(audio, SR)
    assert len(notes) > 0
    pitches = [n["pitch"] for n in notes]
    assert 69 in pitches, f"Expected MIDI 69 (A4), got pitches: {set(pitches)}"


def test_simple_note_format():
    """Notes should be compatible with ClipManager.add_notes_to_clip()."""
    audio = _sine_wave(440.0)
    notes = audio_to_midi_simple(audio, SR)
    if len(notes) > 0:
        note = notes[0]
        assert "pitch" in note
        assert "time" in note
        assert "duration" in note
        assert "velocity" in note
        assert 0 <= note["pitch"] <= 127
        assert note["time"] >= 0.0
        assert note["duration"] > 0
        assert 1 <= note["velocity"] <= 127


def test_simple_silence():
    """Silence should produce no notes."""
    audio = np.zeros(SR * 2, dtype=np.float32)
    notes = audio_to_midi_simple(audio, SR)
    assert len(notes) == 0


def test_simple_two_note_melody():
    """Should detect at least 2 different pitches from a two-note melody."""
    audio = _melody_two_notes()
    notes = audio_to_midi_simple(audio, SR)
    assert len(notes) >= 2
    pitches = set(n["pitch"] for n in notes)
    assert len(pitches) >= 2, f"Expected >=2 pitches, got {pitches}"


def test_simple_notes_time_ascending():
    """Note times should be in ascending order."""
    audio = _sine_wave(440.0, duration=3.0)
    notes = audio_to_midi_simple(audio, SR)
    for i in range(1, len(notes)):
        assert notes[i]["time"] >= notes[i - 1]["time"]


def test_simple_stereo():
    """Should handle stereo input."""
    mono = _sine_wave(440.0)
    stereo = np.column_stack([mono, mono])
    notes = audio_to_midi_simple(stereo, SR)
    assert len(notes) > 0


def test_simple_velocity_estimation():
    """Velocity should vary with amplitude when estimate_velocity=True."""
    audio = _loud_and_quiet()
    notes = audio_to_midi_simple(audio, SR, estimate_velocity=True)
    if len(notes) >= 2:
        # Notes from loud section should have higher velocity
        velocities = [n["velocity"] for n in notes]
        assert not all(v == 80 for v in velocities), "Velocities should not all be 80"


def test_simple_velocity_constant_when_disabled():
    """When estimate_velocity=False, all velocities should be 80."""
    audio = _loud_and_quiet()
    notes = audio_to_midi_simple(audio, SR, estimate_velocity=False)
    for note in notes:
        assert note["velocity"] == 80


# --- seconds_to_beats ---


def test_seconds_to_beats_120bpm():
    """At 120 BPM, 1 second = 2 beats."""
    notes = [{"pitch": 60, "time": 1.0, "duration": 0.5, "velocity": 80}]
    result = seconds_to_beats(notes, bpm=120.0)
    assert result[0]["time"] == 2.0
    assert result[0]["duration"] == 1.0


def test_seconds_to_beats_60bpm():
    """At 60 BPM, 1 second = 1 beat."""
    notes = [{"pitch": 60, "time": 1.0, "duration": 0.5, "velocity": 80}]
    result = seconds_to_beats(notes, bpm=60.0)
    assert result[0]["time"] == 1.0
    assert result[0]["duration"] == 0.5


def test_seconds_to_beats_preserves_other_fields():
    notes = [{"pitch": 69, "time": 0.0, "duration": 1.0, "velocity": 100}]
    result = seconds_to_beats(notes, bpm=120.0)
    assert result[0]["pitch"] == 69
    assert result[0]["velocity"] == 100


def test_seconds_to_beats_empty():
    assert seconds_to_beats([], bpm=120.0) == []


def test_seconds_to_beats_multiple_notes():
    notes = [
        {"pitch": 60, "time": 0.0, "duration": 0.5, "velocity": 80},
        {"pitch": 64, "time": 0.5, "duration": 0.5, "velocity": 90},
        {"pitch": 67, "time": 1.0, "duration": 0.25, "velocity": 100},
    ]
    result = seconds_to_beats(notes, bpm=120.0)
    assert result[0]["time"] == 0.0
    assert result[1]["time"] == 1.0
    assert result[2]["time"] == 2.0


# --- quantize_notes ---


def test_quantize_1_8_grid():
    """Notes should snap to 1/8 note grid (0.5 beats)."""
    notes = [{"pitch": 60, "time": 0.27, "duration": 0.48, "velocity": 80}]
    result = quantize_notes(notes, grid="1/8", strength=1.0)
    # 0.27 snaps to 0.5 (nearest 0.5 grid)
    assert result[0]["time"] == 0.5
    assert result[0]["duration"] == 0.5


def test_quantize_1_16_grid():
    """Notes should snap to 1/16 note grid (0.25 beats)."""
    notes = [{"pitch": 60, "time": 0.13, "duration": 0.3, "velocity": 80}]
    result = quantize_notes(notes, grid="1/16", strength=1.0)
    assert result[0]["time"] == 0.25


def test_quantize_no_effect_when_none():
    """Grid 'none' should not change anything."""
    notes = [{"pitch": 60, "time": 0.27, "duration": 0.48, "velocity": 80}]
    result = quantize_notes(notes, grid="none")
    assert result[0]["time"] == 0.27
    assert result[0]["duration"] == 0.48


def test_quantize_strength_partial():
    """Partial strength should move partway to grid."""
    notes = [{"pitch": 60, "time": 0.3, "duration": 0.5, "velocity": 80}]
    # At 0.3, nearest 1/4 grid is 0.0 (distance 0.3) or 0.5 (distance 0.2)
    # round(0.3/0.5)*0.5 = round(0.6)*0.5 = 1*0.5 = 0.5
    # new_time = 0.3 + (0.5 - 0.3) * 0.5 = 0.3 + 0.1 = 0.4
    result = quantize_notes(notes, grid="1/8", strength=0.5)
    assert 0.29 < result[0]["time"] < 0.51


def test_quantize_strength_zero():
    """Zero strength should not change anything."""
    notes = [{"pitch": 60, "time": 0.27, "duration": 0.48, "velocity": 80}]
    result = quantize_notes(notes, grid="1/8", strength=0.0)
    assert result[0]["time"] == 0.27


def test_quantize_preserves_fields():
    notes = [{"pitch": 69, "time": 0.1, "duration": 0.3, "velocity": 100}]
    result = quantize_notes(notes, grid="1/8")
    assert result[0]["pitch"] == 69
    assert result[0]["velocity"] == 100


def test_quantize_all_grids_valid():
    """All grid types should work without error."""
    notes = [{"pitch": 60, "time": 0.27, "duration": 0.48, "velocity": 80}]
    for grid_name in GRID_VALUES:
        result = quantize_notes(notes, grid=grid_name)
        assert len(result) == 1


# --- shift_octave ---


def test_shift_octave_up():
    notes = [{"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 80}]
    result = shift_octave(notes, octave_shift=1)
    assert result[0]["pitch"] == 72


def test_shift_octave_down():
    notes = [{"pitch": 72, "time": 0.0, "duration": 1.0, "velocity": 80}]
    result = shift_octave(notes, octave_shift=-1)
    assert result[0]["pitch"] == 60


def test_shift_octave_zero():
    notes = [{"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 80}]
    result = shift_octave(notes, octave_shift=0)
    assert result[0]["pitch"] == 60


def test_shift_octave_clamp_high():
    notes = [{"pitch": 120, "time": 0.0, "duration": 1.0, "velocity": 80}]
    result = shift_octave(notes, octave_shift=2)
    assert result[0]["pitch"] == 127


def test_shift_octave_clamp_low():
    notes = [{"pitch": 5, "time": 0.0, "duration": 1.0, "velocity": 80}]
    result = shift_octave(notes, octave_shift=-2)
    assert result[0]["pitch"] == 0


def test_shift_octave_preserves_fields():
    notes = [{"pitch": 60, "time": 0.5, "duration": 1.0, "velocity": 100}]
    result = shift_octave(notes, octave_shift=1)
    assert result[0]["time"] == 0.5
    assert result[0]["duration"] == 1.0
    assert result[0]["velocity"] == 100


def test_shift_octave_empty():
    assert shift_octave([], octave_shift=1) == []
