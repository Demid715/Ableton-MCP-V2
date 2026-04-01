"""Comprehensive tests for audio_to_midi conversion utilities."""

import numpy as np

from src.audio_analysis.audio_to_midi import (
    GRID_VALUES,
    _estimate_rms_velocity,
    audio_to_midi_simple,
    quantize_notes,
    seconds_to_beats,
    shift_octave,
)

SR = 44100


def _sine(freq: float = 440.0, duration: float = 1.0, amp: float = 0.5) -> np.ndarray:
    t = np.linspace(0, duration, int(SR * duration), endpoint=False)
    return (amp * np.sin(2 * np.pi * freq * t)).astype(np.float32)


def _sample_notes() -> list[dict]:
    return [
        {"pitch": 60, "time": 0.0, "duration": 0.5, "velocity": 80},
        {"pitch": 64, "time": 0.5, "duration": 0.5, "velocity": 90},
        {"pitch": 67, "time": 1.0, "duration": 1.0, "velocity": 100},
    ]


# --- GRID_VALUES ---

class TestGridValues:
    def test_all_grids_present(self):
        expected = ["1/4", "1/8", "1/16", "1/32", "1/4T", "1/8T", "1/16T", "none"]
        for grid in expected:
            assert grid in GRID_VALUES

    def test_none_is_zero(self):
        assert GRID_VALUES["none"] == 0.0

    def test_quarter_is_one(self):
        assert GRID_VALUES["1/4"] == 1.0

    def test_eighth_is_half(self):
        assert GRID_VALUES["1/8"] == 0.5

    def test_sixteenth_is_quarter(self):
        assert GRID_VALUES["1/16"] == 0.25

    def test_triplets_are_smaller(self):
        assert GRID_VALUES["1/8T"] < GRID_VALUES["1/8"]
        assert GRID_VALUES["1/4T"] < GRID_VALUES["1/4"]


# --- seconds_to_beats ---

class TestSecondsToBeats:
    def test_basic_conversion_120bpm(self):
        notes = [{"pitch": 60, "time": 1.0, "duration": 0.5, "velocity": 80}]
        result = seconds_to_beats(notes, bpm=120.0)
        assert result[0]["time"] == 2.0  # 1 sec * 2 beats/sec
        assert result[0]["duration"] == 1.0

    def test_preserves_pitch_velocity(self):
        notes = [{"pitch": 72, "time": 1.0, "duration": 0.5, "velocity": 100}]
        result = seconds_to_beats(notes, bpm=120.0)
        assert result[0]["pitch"] == 72
        assert result[0]["velocity"] == 100

    def test_60bpm_one_to_one(self):
        notes = [{"pitch": 60, "time": 1.0, "duration": 1.0, "velocity": 80}]
        result = seconds_to_beats(notes, bpm=60.0)
        assert result[0]["time"] == 1.0
        assert result[0]["duration"] == 1.0

    def test_multiple_notes(self):
        notes = _sample_notes()
        result = seconds_to_beats(notes, bpm=120.0)
        assert len(result) == 3

    def test_empty_list(self):
        assert seconds_to_beats([], bpm=120.0) == []

    def test_preserves_extra_keys(self):
        notes = [{"pitch": 60, "time": 1.0, "duration": 0.5, "velocity": 80, "extra": "data"}]
        result = seconds_to_beats(notes, bpm=120.0)
        assert result[0]["extra"] == "data"


# --- quantize_notes ---

class TestQuantizeNotes:
    def test_snap_to_quarter(self):
        notes = [{"pitch": 60, "time": 0.3, "duration": 0.7, "velocity": 80}]
        result = quantize_notes(notes, grid="1/4", strength=1.0)
        assert result[0]["time"] == 0.0  # Snaps to nearest quarter

    def test_snap_to_eighth(self):
        notes = [{"pitch": 60, "time": 0.3, "duration": 0.4, "velocity": 80}]
        result = quantize_notes(notes, grid="1/8", strength=1.0)
        assert abs(result[0]["time"] - 0.5) < 0.01

    def test_strength_zero_no_change(self):
        notes = [{"pitch": 60, "time": 0.3, "duration": 0.7, "velocity": 80}]
        result = quantize_notes(notes, grid="1/4", strength=0.0)
        assert result == notes

    def test_grid_none_no_change(self):
        notes = [{"pitch": 60, "time": 0.3, "duration": 0.7, "velocity": 80}]
        result = quantize_notes(notes, grid="none")
        assert result == notes

    def test_unknown_grid_no_change(self):
        notes = _sample_notes()
        result = quantize_notes(notes, grid="unknown")
        assert result == notes

    def test_preserves_pitch_velocity(self):
        notes = [{"pitch": 72, "time": 0.3, "duration": 0.5, "velocity": 100}]
        result = quantize_notes(notes, grid="1/4", strength=1.0)
        assert result[0]["pitch"] == 72
        assert result[0]["velocity"] == 100

    def test_minimum_duration(self):
        notes = [{"pitch": 60, "time": 0.0, "duration": 0.01, "velocity": 80}]
        result = quantize_notes(notes, grid="1/4", strength=1.0)
        assert result[0]["duration"] > 0  # Should not be zero

    def test_empty_list(self):
        assert quantize_notes([], grid="1/8") == []

    def test_half_strength(self):
        notes = [{"pitch": 60, "time": 0.3, "duration": 0.5, "velocity": 80}]
        quantize_notes(notes, grid="1/4", strength=1.0)
        half = quantize_notes(notes, grid="1/4", strength=0.5)
        # Half strength should be between original and full
        assert 0.0 <= half[0]["time"] <= 0.3


# --- shift_octave ---

class TestShiftOctave:
    def test_shift_up(self):
        notes = [{"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 80}]
        result = shift_octave(notes, octave_shift=1)
        assert result[0]["pitch"] == 72

    def test_shift_down(self):
        notes = [{"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 80}]
        result = shift_octave(notes, octave_shift=-1)
        assert result[0]["pitch"] == 48

    def test_no_shift(self):
        notes = _sample_notes()
        result = shift_octave(notes, octave_shift=0)
        assert result == notes

    def test_clamp_to_127(self):
        notes = [{"pitch": 120, "time": 0.0, "duration": 1.0, "velocity": 80}]
        result = shift_octave(notes, octave_shift=2)
        assert result[0]["pitch"] == 127

    def test_clamp_to_0(self):
        notes = [{"pitch": 10, "time": 0.0, "duration": 1.0, "velocity": 80}]
        result = shift_octave(notes, octave_shift=-2)
        assert result[0]["pitch"] == 0

    def test_preserves_other_fields(self):
        notes = [{"pitch": 60, "time": 1.5, "duration": 0.5, "velocity": 100}]
        result = shift_octave(notes, octave_shift=1)
        assert result[0]["time"] == 1.5
        assert result[0]["duration"] == 0.5
        assert result[0]["velocity"] == 100

    def test_multiple_notes(self):
        notes = _sample_notes()
        result = shift_octave(notes, octave_shift=-1)
        assert len(result) == 3
        assert result[0]["pitch"] == 48
        assert result[1]["pitch"] == 52
        assert result[2]["pitch"] == 55

    def test_empty_list(self):
        assert shift_octave([], octave_shift=1) == []


# --- _estimate_rms_velocity ---

class TestEstimateRMSVelocity:
    def test_loud_signal_high_velocity(self):
        audio = _sine(amp=0.8)
        vel = _estimate_rms_velocity(audio, SR, 0.0, 0.5)
        assert vel > 80

    def test_quiet_signal_lower_velocity(self):
        audio = _sine(amp=0.05)
        vel = _estimate_rms_velocity(audio, SR, 0.0, 0.5)
        assert vel < 80

    def test_velocity_in_range(self):
        audio = _sine(amp=0.5)
        vel = _estimate_rms_velocity(audio, SR, 0.0, 0.5)
        assert 1 <= vel <= 127

    def test_silence_min_velocity(self):
        audio = np.zeros(SR, dtype=np.float32)
        vel = _estimate_rms_velocity(audio, SR, 0.0, 0.5)
        assert vel == 40  # min_vel default

    def test_custom_range(self):
        audio = _sine(amp=0.5)
        vel = _estimate_rms_velocity(audio, SR, 0.0, 0.5, min_vel=60, max_vel=100)
        assert 60 <= vel <= 100


# --- audio_to_midi_simple ---

class TestAudioToMidiSimple:
    def test_returns_list(self):
        audio = _sine(freq=440, duration=2.0, amp=0.8)
        result = audio_to_midi_simple(audio, SR)
        assert isinstance(result, list)

    def test_note_format(self):
        audio = _sine(freq=440, duration=2.0, amp=0.8)
        result = audio_to_midi_simple(audio, SR)
        if len(result) > 0:
            note = result[0]
            assert "pitch" in note
            assert "time" in note
            assert "duration" in note
            assert "velocity" in note

    def test_pitch_near_a4(self):
        audio = _sine(freq=440, duration=2.0, amp=0.8)
        result = audio_to_midi_simple(audio, SR)
        if len(result) > 0:
            # A4 = MIDI 69
            assert any(abs(n["pitch"] - 69) < 3 for n in result)

    def test_silence_no_notes(self):
        audio = np.zeros(SR * 2, dtype=np.float32)
        result = audio_to_midi_simple(audio, SR)
        assert len(result) == 0

    def test_stereo_input(self):
        mono = _sine(freq=440, duration=2.0, amp=0.8)
        stereo = np.column_stack([mono, mono])
        result = audio_to_midi_simple(stereo, SR)
        assert isinstance(result, list)

    def test_no_velocity_estimation(self):
        audio = _sine(freq=440, duration=2.0, amp=0.8)
        result = audio_to_midi_simple(audio, SR, estimate_velocity=False)
        for note in result:
            assert note["velocity"] == 80  # Default constant

    def test_note_times_are_seconds(self):
        audio = _sine(freq=440, duration=2.0, amp=0.8)
        result = audio_to_midi_simple(audio, SR)
        for note in result:
            assert note["time"] >= 0.0
            assert note["time"] < 2.5  # Should be within audio duration

    def test_note_durations_positive(self):
        audio = _sine(freq=440, duration=2.0, amp=0.8)
        result = audio_to_midi_simple(audio, SR)
        for note in result:
            assert note["duration"] > 0.0

    def test_pitch_range(self):
        audio = _sine(freq=440, duration=2.0, amp=0.8)
        result = audio_to_midi_simple(audio, SR)
        for note in result:
            assert 0 <= note["pitch"] <= 127
