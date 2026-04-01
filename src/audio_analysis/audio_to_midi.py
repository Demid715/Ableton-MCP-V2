"""Audio-to-MIDI conversion via basic-pitch + librosa fallback."""

from typing import Any

import numpy as np

from src.shared.logger import get_logger

logger = get_logger(__name__)

# MidiNote-compatible dict type (same as clip_manager.MidiNote)
MidiNoteDict = dict[str, Any]

# Quantization grid values in beats
GRID_VALUES: dict[str, float] = {
    "1/4": 1.0,
    "1/8": 0.5,
    "1/16": 0.25,
    "1/32": 0.125,
    "1/4T": 1.0 / 3.0,
    "1/8T": 0.5 / 3.0,
    "1/16T": 0.25 / 3.0,
    "none": 0.0,
}


def _to_mono(audio: np.ndarray) -> np.ndarray:
    if audio.ndim == 2:
        return np.mean(audio, axis=1)
    return audio


def seconds_to_beats(
    notes: list[MidiNoteDict],
    bpm: float = 120.0,
) -> list[MidiNoteDict]:
    """Convert note times from seconds to beats.

    Args:
        notes: Notes with time/duration in seconds.
        bpm: Tempo in beats per minute.

    Returns:
        New list with time/duration converted to beats.
    """
    factor = bpm / 60.0
    return [
        {
            **note,
            "time": round(note["time"] * factor, 4),
            "duration": round(note["duration"] * factor, 4),
        }
        for note in notes
    ]


def quantize_notes(
    notes: list[MidiNoteDict],
    grid: str = "1/8",
    strength: float = 1.0,
) -> list[MidiNoteDict]:
    """Quantize note start times and durations to a musical grid.

    Args:
        notes: Notes with time/duration in beats.
        grid: Grid size ('1/4', '1/8', '1/16', '1/32', '1/4T', '1/8T', '1/16T', 'none').
        strength: Quantize strength 0.0 (no change) to 1.0 (full snap).

    Returns:
        New list with quantized time/duration values.
    """
    grid_size = GRID_VALUES.get(grid, 0.0)
    if grid_size <= 0 or strength <= 0:
        return notes

    strength = min(1.0, max(0.0, strength))

    result: list[MidiNoteDict] = []
    for note in notes:
        raw_time = note["time"]
        snapped_time = round(raw_time / grid_size) * grid_size
        new_time = raw_time + (snapped_time - raw_time) * strength

        raw_dur = note["duration"]
        # Snap duration to nearest grid, but minimum 1 grid unit
        snapped_dur = max(grid_size, round(raw_dur / grid_size) * grid_size)
        new_dur = raw_dur + (snapped_dur - raw_dur) * strength

        result.append({
            **note,
            "time": round(new_time, 4),
            "duration": round(max(grid_size * 0.5, new_dur), 4),
        })

    return result


def shift_octave(
    notes: list[MidiNoteDict],
    octave_shift: int = 0,
) -> list[MidiNoteDict]:
    """Shift all notes by N octaves (12 semitones each).

    Args:
        notes: MIDI notes.
        octave_shift: Number of octaves to shift (+1 = up, -1 = down).

    Returns:
        New list with shifted pitches, clamped to 0–127.
    """
    if octave_shift == 0:
        return notes

    shift = octave_shift * 12
    return [
        {**note, "pitch": max(0, min(127, note["pitch"] + shift))}
        for note in notes
    ]


def audio_to_midi(
    audio: np.ndarray,
    sr: int = 44100,
    onset_threshold: float = 0.5,
    frame_threshold: float = 0.3,
    min_note_length_ms: float = 50.0,
    min_frequency: float | None = None,
    max_frequency: float | None = None,
) -> list[MidiNoteDict]:
    """Convert audio to MIDI notes using basic-pitch.

    Output times are in seconds. Use seconds_to_beats() to convert
    for ClipManager compatibility.

    Args:
        audio: Audio samples (mono or stereo), float32.
        sr: Sample rate.
        onset_threshold: Onset detection sensitivity (0.0-1.0, higher = fewer notes).
        frame_threshold: Frame activation threshold (0.0-1.0).
        min_note_length_ms: Minimum note duration in milliseconds.
        min_frequency: Minimum pitch frequency (Hz), or None for default.
        max_frequency: Maximum pitch frequency (Hz), or None for default.

    Returns:
        List of MidiNote dicts: {pitch, time, duration, velocity}.
        Time/duration in seconds.
    """
    from basic_pitch.inference import predict  # lazy import — heavy dependency

    mono = _to_mono(audio).astype(np.float32)

    logger.info(
        "Running basic-pitch inference on %d samples (%.1fs)...",
        len(mono),
        len(mono) / sr,
    )

    # basic-pitch min_note_len is in frames (at ~86 fps model output rate)
    # Convert ms to approximate frames: ms / 1000 * 86
    min_note_frames = max(1, int(min_note_length_ms / 1000.0 * 86))

    model_output, midi_data, note_events = predict(
        mono,
        onset_threshold=onset_threshold,
        frame_threshold=frame_threshold,
        min_note_len=min_note_frames,
        min_freq=min_frequency,
        max_freq=max_frequency,
        model_or_model_path=None,  # use default model
    )

    notes: list[MidiNoteDict] = []

    for start_sec, end_sec, midi_pitch, velocity_float, *_ in note_events:
        duration = max(0.01, end_sec - start_sec)
        velocity = max(1, min(127, int(velocity_float * 127)))

        notes.append({
            "pitch": int(midi_pitch),
            "time": round(float(start_sec), 4),
            "duration": round(float(duration), 4),
            "velocity": velocity,
        })

    logger.info("Converted audio to %d MIDI notes", len(notes))
    return notes


def _estimate_rms_velocity(
    audio: np.ndarray,
    sr: int,
    time_sec: float,
    duration_sec: float,
    min_vel: int = 40,
    max_vel: int = 120,
) -> int:
    """Estimate MIDI velocity from RMS energy in a note's time window."""
    start_sample = int(time_sec * sr)
    end_sample = int((time_sec + duration_sec) * sr)
    start_sample = max(0, min(start_sample, len(audio) - 1))
    end_sample = max(start_sample + 1, min(end_sample, len(audio)))

    chunk = audio[start_sample:end_sample]
    rms = float(np.sqrt(np.mean(chunk**2)))

    # Normalize: typical vocal/instrument RMS is 0.01–0.5
    # Map to velocity range
    normalized = min(1.0, max(0.0, rms / 0.4))
    velocity = int(min_vel + normalized * (max_vel - min_vel))
    return max(1, min(127, velocity))


def audio_to_midi_simple(
    audio: np.ndarray,
    sr: int = 44100,
    estimate_velocity: bool = True,
) -> list[MidiNoteDict]:
    """Audio-to-MIDI using librosa pitch tracking (no basic-pitch needed).

    Faster but monophonic only. Estimates velocity from RMS energy.

    Args:
        audio: Audio samples.
        sr: Sample rate.
        estimate_velocity: If True, derive velocity from audio energy.
            If False, use constant velocity 80.

    Returns:
        List of MidiNote dicts: {pitch, time, duration, velocity}.
        Time/duration in seconds.
    """
    import librosa

    mono = _to_mono(audio).astype(np.float32)

    # Pitch tracking with pyin
    f0, voiced, _ = librosa.pyin(mono, fmin=65.0, fmax=2100.0, sr=sr)
    times = librosa.times_like(f0, sr=sr)

    notes: list[MidiNoteDict] = []
    current_note: MidiNoteDict | None = None

    for t, freq, is_voiced in zip(times, f0, voiced):
        if is_voiced and not np.isnan(freq) and freq > 0:
            midi = int(round(librosa.hz_to_midi(freq)))

            if current_note is None or current_note["pitch"] != midi:
                # End previous note
                if current_note is not None:
                    current_note["duration"] = round(
                        float(t) - current_note["time"], 4
                    )
                    if current_note["duration"] > 0.01:
                        if estimate_velocity:
                            current_note["velocity"] = _estimate_rms_velocity(
                                mono, sr, current_note["time"], current_note["duration"]
                            )
                        notes.append(current_note)

                # Start new note
                current_note = {
                    "pitch": midi,
                    "time": round(float(t), 4),
                    "duration": 0.0,
                    "velocity": 80,
                }
        else:
            # Unvoiced — end current note
            if current_note is not None:
                current_note["duration"] = round(
                    float(t) - current_note["time"], 4
                )
                if current_note["duration"] > 0.01:
                    if estimate_velocity:
                        current_note["velocity"] = _estimate_rms_velocity(
                            mono, sr, current_note["time"], current_note["duration"]
                        )
                    notes.append(current_note)
                current_note = None

    # Final note
    if current_note is not None and len(times) > 0:
        current_note["duration"] = round(
            float(times[-1]) - current_note["time"], 4
        )
        if current_note["duration"] > 0.01:
            if estimate_velocity:
                current_note["velocity"] = _estimate_rms_velocity(
                    mono, sr, current_note["time"], current_note["duration"]
                )
            notes.append(current_note)

    logger.info("Simple pitch tracking: %d notes detected", len(notes))
    return notes
