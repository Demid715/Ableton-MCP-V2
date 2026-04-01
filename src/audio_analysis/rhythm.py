"""BPM detection, beat tracking, onset detection."""

import librosa
import numpy as np

from src.shared.logger import get_logger

logger = get_logger(__name__)


def _to_mono(audio: np.ndarray) -> np.ndarray:
    """Convert stereo to mono by averaging channels."""
    if audio.ndim == 2:
        return np.mean(audio, axis=1)
    return audio


def detect_tempo(audio: np.ndarray, sr: int = 44100) -> float:
    """Detect BPM (tempo) of audio.

    Args:
        audio: Audio samples (mono or stereo).
        sr: Sample rate.

    Returns:
        Estimated BPM as float.
    """
    mono = _to_mono(audio).astype(np.float32)
    tempo, _ = librosa.beat.beat_track(y=mono, sr=sr)
    bpm = float(np.atleast_1d(tempo)[0])
    logger.debug("Detected tempo: %.1f BPM", bpm)
    return round(bpm, 1)


def detect_beats(audio: np.ndarray, sr: int = 44100) -> list[float]:
    """Detect beat positions in seconds.

    Args:
        audio: Audio samples.
        sr: Sample rate.

    Returns:
        List of beat timestamps in seconds.
    """
    mono = _to_mono(audio).astype(np.float32)
    _, beat_frames = librosa.beat.beat_track(y=mono, sr=sr)
    beat_times = librosa.frames_to_time(beat_frames, sr=sr)
    return [round(float(t), 3) for t in beat_times]


def detect_onsets(audio: np.ndarray, sr: int = 44100) -> list[float]:
    """Detect onset positions (note/hit starts) in seconds.

    Args:
        audio: Audio samples.
        sr: Sample rate.

    Returns:
        List of onset timestamps in seconds.
    """
    mono = _to_mono(audio).astype(np.float32)
    onset_frames = librosa.onset.onset_detect(y=mono, sr=sr)
    onset_times = librosa.frames_to_time(onset_frames, sr=sr)
    return [round(float(t), 3) for t in onset_times]
