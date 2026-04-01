"""Key detection, chord recognition, scale/mode detection, pitch tracking."""

from typing import Any

import librosa
import numpy as np

from src.shared.logger import get_logger

logger = get_logger(__name__)

# Key names for Krumhansl-Schmuckler algorithm
KEY_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

# Krumhansl-Kessler key profiles
MAJOR_PROFILE = np.array(
    [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]
)
MINOR_PROFILE = np.array(
    [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17]
)

# Extended chord templates — covers R&B, pop, jazz voicings
CHORD_TEMPLATES: dict[str, list[int]] = {
    # Triads
    "maj": [0, 4, 7],
    "min": [0, 3, 7],
    "dim": [0, 3, 6],
    "aug": [0, 4, 8],
    "sus2": [0, 2, 7],
    "sus4": [0, 5, 7],
    # Sevenths
    "7": [0, 4, 7, 10],
    "m7": [0, 3, 7, 10],
    "maj7": [0, 4, 7, 11],
    "dim7": [0, 3, 6, 9],
    "m7b5": [0, 3, 6, 10],
    # Extended (R&B essentials)
    "9": [0, 4, 7, 10, 2],
    "m9": [0, 3, 7, 10, 2],
    "maj9": [0, 4, 7, 11, 2],
    "add9": [0, 4, 7, 2],
    "madd9": [0, 3, 7, 2],
    "11": [0, 4, 7, 10, 2, 5],
    "m11": [0, 3, 7, 10, 2, 5],
    "13": [0, 4, 7, 10, 2, 9],
    # Sixths
    "6": [0, 4, 7, 9],
    "m6": [0, 3, 7, 9],
    # Additional voicings
    "mMaj7": [0, 3, 7, 11],
    "aug7": [0, 4, 8, 10],
    "7sus4": [0, 5, 7, 10],
    "add11": [0, 4, 7, 5],
    "69": [0, 4, 7, 9, 2],
    "7b5": [0, 4, 6, 10],
    "7#5": [0, 4, 8, 10],
    "7b9": [0, 4, 7, 10, 1],
    "7#9": [0, 4, 7, 10, 3],
    "7#11": [0, 4, 7, 10, 6],
    "m13": [0, 3, 7, 10, 2, 9],
    "dom13": [0, 4, 7, 10, 2, 9],
}

# Scale/mode intervals (semitones from root)
SCALE_TEMPLATES: dict[str, list[int]] = {
    "major": [0, 2, 4, 5, 7, 9, 11],
    "natural_minor": [0, 2, 3, 5, 7, 8, 10],
    "harmonic_minor": [0, 2, 3, 5, 7, 8, 11],
    "melodic_minor": [0, 2, 3, 5, 7, 9, 11],
    "dorian": [0, 2, 3, 5, 7, 9, 10],
    "mixolydian": [0, 2, 4, 5, 7, 9, 10],
    "phrygian": [0, 1, 3, 5, 7, 8, 10],
    "lydian": [0, 2, 4, 6, 7, 9, 11],
    "locrian": [0, 1, 3, 5, 6, 8, 10],
    "phrygian_dominant": [0, 1, 4, 5, 7, 8, 10],
    "lydian_dominant": [0, 2, 4, 6, 7, 9, 10],
    "whole_tone": [0, 2, 4, 6, 8, 10],
    "altered": [0, 1, 3, 4, 6, 8, 10],
    "pentatonic_major": [0, 2, 4, 7, 9],
    "pentatonic_minor": [0, 3, 5, 7, 10],
    "blues": [0, 3, 5, 6, 7, 10],
    "hirajoshi": [0, 2, 3, 7, 8],
    "hungarian_minor": [0, 2, 3, 6, 7, 8, 11],
}


def _to_mono(audio: np.ndarray) -> np.ndarray:
    if audio.ndim == 2:
        return np.mean(audio, axis=1)
    return audio


def _midi_to_note_name(midi: int) -> str:
    """Convert MIDI number to note name (e.g., 69 -> 'A4')."""
    note = KEY_NAMES[midi % 12]
    octave = (midi // 12) - 1
    return f"{note}{octave}"


def detect_key(audio: np.ndarray, sr: int = 44100) -> dict[str, Any]:
    """Detect musical key using chroma features + Krumhansl-Schmuckler.

    Uses HPSS (harmonic-percussive separation) to isolate harmonic content
    for more accurate key detection. Also returns the second-best candidate
    to help distinguish ambiguous keys (e.g., C major vs A minor).

    Args:
        audio: Audio samples.
        sr: Sample rate.

    Returns:
        Dict with key, mode, confidence, and alternative candidate.
    """
    mono = _to_mono(audio).astype(np.float32)

    # Separate harmonics for cleaner chroma
    harmonic = librosa.effects.harmonic(mono)
    chroma = librosa.feature.chroma_cqt(y=harmonic, sr=sr)
    chroma_avg = np.mean(chroma, axis=1)  # 12-element vector

    results: list[tuple[float, str, str]] = []

    for shift in range(12):
        rolled = np.roll(chroma_avg, -shift)

        corr_maj = float(np.corrcoef(rolled, MAJOR_PROFILE)[0, 1])
        results.append((corr_maj, KEY_NAMES[shift], "major"))

        corr_min = float(np.corrcoef(rolled, MINOR_PROFILE)[0, 1])
        results.append((corr_min, KEY_NAMES[shift], "minor"))

    # Sort by correlation descending
    results.sort(key=lambda x: x[0], reverse=True)

    best_corr, best_key, best_mode = results[0]
    alt_corr, alt_key, alt_mode = results[1]

    confidence = max(0.0, min(1.0, (best_corr + 1.0) / 2.0))
    alt_confidence = max(0.0, min(1.0, (alt_corr + 1.0) / 2.0))

    logger.debug(
        "Detected key: %s %s (confidence=%.2f)", best_key, best_mode, confidence
    )
    return {
        "key": best_key,
        "mode": best_mode,
        "confidence": round(confidence, 3),
        "alternative": {
            "key": alt_key,
            "mode": alt_mode,
            "confidence": round(alt_confidence, 3),
        },
    }


def detect_chords(
    audio: np.ndarray,
    sr: int = 44100,
    hop_length: int = 8192,
    min_duration_sec: float = 0.3,
) -> list[dict[str, Any]]:
    """Detect chords over time with smoothing and confidence.

    Uses extended chord templates (21 types) covering R&B/pop voicings.
    Applies segmentation: consecutive identical chords are merged,
    and chords shorter than min_duration_sec are absorbed by neighbors.

    Args:
        audio: Audio samples.
        sr: Sample rate.
        hop_length: Analysis hop size in samples.
        min_duration_sec: Minimum chord duration for output.

    Returns:
        List of dicts: {time_start, time_end, duration, chord_name, confidence}.
    """
    mono = _to_mono(audio).astype(np.float32)

    # Use harmonics only for cleaner chord detection
    harmonic = librosa.effects.harmonic(mono)
    chroma = librosa.feature.chroma_cqt(y=harmonic, sr=sr, hop_length=hop_length)
    times = librosa.frames_to_time(
        np.arange(chroma.shape[1]), sr=sr, hop_length=hop_length
    )

    # Classify each frame
    raw_chords: list[tuple[str, float, float]] = []  # (chord, time, confidence)

    for frame_idx in range(chroma.shape[1]):
        frame = chroma[:, frame_idx]
        frame_norm = np.linalg.norm(frame)

        if frame_norm < 1e-6:
            raw_chords.append(("N", float(times[frame_idx]), 0.0))
            continue

        best_score = -1.0
        best_chord = "N"

        for root in range(12):
            for quality, intervals in CHORD_TEMPLATES.items():
                template = np.zeros(12)
                for interval in intervals:
                    template[(root + interval) % 12] = 1.0

                t_norm = np.linalg.norm(template)
                score = float(np.dot(frame, template) / (frame_norm * t_norm + 1e-10))
                if score > best_score:
                    best_score = score
                    suffix = "" if quality == "maj" else quality
                    best_chord = f"{KEY_NAMES[root]}{suffix}"

        raw_chords.append((best_chord, float(times[frame_idx]), best_score))

    # Segmentation: merge consecutive identical chords
    if not raw_chords:
        return []

    segments: list[dict[str, Any]] = []
    cur_chord, cur_start, cur_conf_sum = raw_chords[0][0], raw_chords[0][1], raw_chords[0][2]
    cur_count = 1

    for chord, t, conf in raw_chords[1:]:
        if chord == cur_chord:
            cur_conf_sum += conf
            cur_count += 1
        else:
            segments.append({
                "time_start": round(cur_start, 3),
                "time_end": round(t, 3),
                "duration": round(t - cur_start, 3),
                "chord_name": cur_chord,
                "confidence": round(cur_conf_sum / cur_count, 3),
            })
            cur_chord, cur_start, cur_conf_sum, cur_count = chord, t, conf, 1

    # Final segment
    total_dur = len(mono) / sr
    segments.append({
        "time_start": round(cur_start, 3),
        "time_end": round(total_dur, 3),
        "duration": round(total_dur - cur_start, 3),
        "chord_name": cur_chord,
        "confidence": round(cur_conf_sum / cur_count, 3),
    })

    # Filter out very short segments (absorb into neighbors)
    filtered: list[dict[str, Any]] = []
    for seg in segments:
        if seg["duration"] < min_duration_sec:
            if filtered:
                # Absorb into previous segment
                filtered[-1]["time_end"] = seg["time_end"]
                filtered[-1]["duration"] = round(
                    filtered[-1]["time_end"] - filtered[-1]["time_start"], 3
                )
            else:
                # First segment is short — buffer it, will merge with next
                filtered.append(seg)
        else:
            if filtered and filtered[-1]["duration"] < min_duration_sec:
                # Previous buffered short segment — absorb it into this one
                seg["time_start"] = filtered[-1]["time_start"]
                seg["duration"] = round(seg["time_end"] - seg["time_start"], 3)
                filtered[-1] = seg
            else:
                filtered.append(seg)

    return filtered


def detect_scale(
    audio: np.ndarray,
    sr: int = 44100,
) -> dict[str, Any]:
    """Detect the most likely musical scale/mode.

    Tests all roots x all scale templates against the chroma profile.
    Returns the best match plus the full set of notes in the detected scale.

    Args:
        audio: Audio samples.
        sr: Sample rate.

    Returns:
        Dict with root, scale_name, confidence, notes (list of note names),
        and intervals (semitones from root).
    """
    mono = _to_mono(audio).astype(np.float32)
    harmonic = librosa.effects.harmonic(mono)
    chroma = librosa.feature.chroma_cqt(y=harmonic, sr=sr)
    chroma_avg = np.mean(chroma, axis=1)

    # Normalize chroma
    chroma_norm = np.linalg.norm(chroma_avg)
    if chroma_norm < 1e-6:
        return {
            "root": "C",
            "scale_name": "unknown",
            "confidence": 0.0,
            "notes": [],
            "intervals": [],
        }

    best_score = -1.0
    best_root = 0
    best_scale = "major"

    for root in range(12):
        for scale_name, intervals in SCALE_TEMPLATES.items():
            template = np.zeros(12)
            for interval in intervals:
                template[(root + interval) % 12] = 1.0

            t_norm = np.linalg.norm(template)
            score = float(
                np.dot(chroma_avg, template) / (chroma_norm * t_norm + 1e-10)
            )
            if score > best_score:
                best_score = score
                best_root = root
                best_scale = scale_name

    intervals = SCALE_TEMPLATES[best_scale]
    notes = [KEY_NAMES[(best_root + i) % 12] for i in intervals]

    return {
        "root": KEY_NAMES[best_root],
        "scale_name": best_scale,
        "confidence": round(min(1.0, max(0.0, best_score)), 3),
        "notes": notes,
        "intervals": intervals,
    }


def track_pitch(
    audio: np.ndarray,
    sr: int = 44100,
    fmin: float = 65.0,
    fmax: float = 2100.0,
) -> list[dict[str, Any]]:
    """Track pitch (fundamental frequency) over time.

    Uses librosa's pyin for monophonic pitch tracking.

    Args:
        audio: Audio samples.
        sr: Sample rate.
        fmin: Minimum frequency (Hz).
        fmax: Maximum frequency (Hz).

    Returns:
        List of dicts: {time, frequency_hz, midi_note, note_name}.
        Only includes frames where pitch was detected.
    """
    mono = _to_mono(audio).astype(np.float32)
    f0, voiced_flag, _ = librosa.pyin(mono, fmin=fmin, fmax=fmax, sr=sr)

    times = librosa.times_like(f0, sr=sr)
    result: list[dict[str, Any]] = []

    for t, freq, voiced in zip(times, f0, voiced_flag):
        if voiced and not np.isnan(freq) and freq > 0:
            midi = int(round(librosa.hz_to_midi(freq)))
            result.append({
                "time": round(float(t), 3),
                "frequency_hz": round(float(freq), 1),
                "midi_note": midi,
                "note_name": _midi_to_note_name(midi),
            })

    return result


def estimate_tuning(audio: np.ndarray, sr: int = 44100) -> float:
    """Estimate tuning deviation from A440 in cents.

    Args:
        audio: Audio samples.
        sr: Sample rate.

    Returns:
        Deviation in cents (positive = sharp, negative = flat).
        Typical range: -50 to +50 cents.
    """
    mono = _to_mono(audio).astype(np.float32)
    tuning = librosa.estimate_tuning(y=mono, sr=sr)
    # librosa returns in fractions of a semitone (1 semitone = 100 cents)
    return round(float(tuning) * 100, 1)
