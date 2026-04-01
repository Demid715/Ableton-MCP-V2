"""LUFS, RMS, peak measurement, clipping detection."""

from typing import Any

import numpy as np
import pyloudnorm as pyln

from src.shared.logger import get_logger

logger = get_logger(__name__)

# Clipping threshold: samples at or above this absolute value
CLIP_THRESHOLD = 0.999


def _to_mono(audio: np.ndarray) -> np.ndarray:
    """Convert stereo to mono by averaging channels."""
    if audio.ndim == 2:
        return np.mean(audio, axis=1)
    return audio


def _ensure_2d(audio: np.ndarray) -> np.ndarray:
    """Ensure audio is at least 2D for pyloudnorm (samples, channels)."""
    if audio.ndim == 1:
        return audio.reshape(-1, 1)
    return audio


def measure_loudness(audio: np.ndarray, sr: int = 44100) -> dict[str, float]:
    """Measure loudness: integrated LUFS, short-term, momentary.

    Args:
        audio: Audio samples (mono or stereo).
        sr: Sample rate.

    Returns:
        Dict with integrated_lufs, short_term_lufs, momentary_lufs.
    """
    audio_2d = _ensure_2d(audio.astype(np.float64))
    meter = pyln.Meter(sr)

    try:
        integrated = float(meter.integrated_loudness(audio_2d))
    except Exception:
        integrated = -70.0

    # Short-term LUFS: 3-second window (last 3 seconds)
    window_samples = min(len(audio_2d), sr * 3)
    try:
        short_term = float(meter.integrated_loudness(audio_2d[-window_samples:]))
    except Exception:
        short_term = -70.0

    # Momentary LUFS: 400ms window (last 400ms)
    momentary_samples = min(len(audio_2d), int(sr * 0.4))
    try:
        momentary = float(meter.integrated_loudness(audio_2d[-momentary_samples:]))
    except Exception:
        momentary = -70.0

    return {
        "integrated_lufs": round(integrated, 1),
        "short_term_lufs": round(short_term, 1),
        "momentary_lufs": round(momentary, 1),
    }


def measure_rms(audio: np.ndarray, sr: int = 44100) -> float:  # noqa: ARG001
    """Measure RMS level in dB.

    Args:
        audio: Audio samples.
        sr: Sample rate (unused, for API consistency).

    Returns:
        RMS level in dBFS.
    """
    mono = _to_mono(audio)
    rms = float(np.sqrt(np.mean(mono ** 2)))
    if rms <= 0:
        return -120.0
    return round(20.0 * np.log10(rms), 1)


def measure_peak(audio: np.ndarray, sr: int = 44100) -> dict[str, float]:  # noqa: ARG001
    """Measure peak and true peak levels.

    Args:
        audio: Audio samples.
        sr: Sample rate (unused, for API consistency).

    Returns:
        Dict with peak_db and true_peak_db (both in dBFS).
    """
    mono = _to_mono(audio)
    peak = float(np.max(np.abs(mono)))

    if peak <= 0:
        return {"peak_db": -120.0, "true_peak_db": -120.0}

    peak_db = round(20.0 * np.log10(peak), 1)

    # True peak approximation: 4x oversampled peak
    # Simple linear interpolation between samples for a basic estimate
    if len(mono) > 1:
        # Upsample by 4x using linear interpolation
        indices = np.arange(0, len(mono) - 1, 0.25)
        upsampled = np.interp(indices, np.arange(len(mono)), mono)
        true_peak = float(np.max(np.abs(upsampled)))
        true_peak_db = round(20.0 * np.log10(max(true_peak, 1e-10)), 1)
    else:
        true_peak_db = peak_db

    return {"peak_db": peak_db, "true_peak_db": true_peak_db}


def detect_clipping(audio: np.ndarray, sr: int = 44100) -> dict[str, Any]:  # noqa: ARG001
    """Detect clipping (samples at or near maximum amplitude).

    Args:
        audio: Audio samples.
        sr: Sample rate (unused, for API consistency).

    Returns:
        Dict with has_clipping, clipped_samples count, and percentage.
    """
    mono = _to_mono(audio)
    clipped = np.abs(mono) >= CLIP_THRESHOLD
    clipped_count = int(np.sum(clipped))
    total = len(mono)
    percentage = round(100.0 * clipped_count / total, 4) if total > 0 else 0.0

    return {
        "has_clipping": clipped_count > 0,
        "clipped_samples": clipped_count,
        "percentage": percentage,
    }


def measure_plr(audio: np.ndarray, sr: int = 44100) -> float:
    """Measure PLR (Peak-to-Loudness Ratio).

    PLR = True Peak (dBTP) - Integrated LUFS.
    Higher PLR = more dynamic headroom. >12 = high quality, >10 = acceptable.

    Args:
        audio: Audio samples.
        sr: Sample rate.

    Returns:
        PLR value in dB.
    """
    peaks = measure_peak(audio, sr)
    loudness = measure_loudness(audio, sr)
    true_peak = peaks["true_peak_db"]
    integrated = loudness["integrated_lufs"]
    if integrated <= -70.0:
        return 0.0
    return round(true_peak - integrated, 1)


def measure_lra(audio: np.ndarray, sr: int = 44100) -> float:
    """Measure LRA (Loudness Range) — difference between soft and loud passages.

    Uses short-term loudness (3s windows) with 10th and 95th percentile.
    6-12 LU = expressive, <4 LU = static/over-compressed.

    Args:
        audio: Audio samples.
        sr: Sample rate.

    Returns:
        LRA in LU (Loudness Units).
    """
    audio_2d = _ensure_2d(audio.astype(np.float64))
    meter = pyln.Meter(sr)

    # Compute short-term loudness in 3-second windows with 1-second hop
    window_samples = sr * 3
    hop_samples = sr
    st_values: list[float] = []

    offset = 0
    while offset + window_samples <= len(audio_2d):
        chunk = audio_2d[offset:offset + window_samples]
        try:
            val = float(meter.integrated_loudness(chunk))
            if val > -70.0:  # Gate silence
                st_values.append(val)
        except Exception:
            pass
        offset += hop_samples

    if len(st_values) < 2:
        return 0.0

    arr = np.array(st_values)
    low = float(np.percentile(arr, 10))
    high = float(np.percentile(arr, 95))
    return round(high - low, 1)


def measure_psr(audio: np.ndarray, sr: int = 44100) -> float:
    """Measure PSR (Peak-to-Short-term-loudness Ratio).

    PSR = True Peak (dBTP) - max Short-term LUFS.
    >10 = good dynamics, lower = more crushed.

    Args:
        audio: Audio samples.
        sr: Sample rate.

    Returns:
        PSR value in dB.
    """
    audio_2d = _ensure_2d(audio.astype(np.float64))
    meter = pyln.Meter(sr)
    peaks = measure_peak(audio, sr)
    true_peak = peaks["true_peak_db"]

    # Find max short-term LUFS across 3-second windows
    window_samples = sr * 3
    hop_samples = sr
    max_st = -70.0

    offset = 0
    while offset + window_samples <= len(audio_2d):
        chunk = audio_2d[offset:offset + window_samples]
        try:
            val = float(meter.integrated_loudness(chunk))
            if val > max_st:
                max_st = val
        except Exception:
            pass
        offset += hop_samples

    if max_st <= -70.0:
        return 0.0

    return round(true_peak - max_st, 1)


def get_mastering_metrics(audio: np.ndarray, sr: int = 44100) -> dict[str, Any]:
    """Get comprehensive mastering metrics combining all loudness measurements.

    Returns integrated LUFS, true peak, PLR, LRA, PSR, dynamic range,
    clipping info, and quality assessment.

    Args:
        audio: Audio samples.
        sr: Sample rate.

    Returns:
        Dict with all mastering-relevant metrics and quality assessment.
    """
    loudness = measure_loudness(audio, sr)
    peaks = measure_peak(audio, sr)
    rms_db = measure_rms(audio, sr)
    clipping = detect_clipping(audio, sr)
    dynamic_range = get_dynamic_range(audio, sr)
    plr = measure_plr(audio, sr)
    lra = measure_lra(audio, sr)
    psr = measure_psr(audio, sr)

    # Quality assessment
    issues: list[str] = []
    if plr < 10:
        issues.append(f"PLR {plr} dB is low (<10), consider more headroom")
    if lra < 4:
        issues.append(f"LRA {lra} LU is too narrow (<4), mix sounds static")
    if psr < 10:
        issues.append(f"PSR {psr} dB is low (<10), short-term peaks are crushed")
    if peaks["true_peak_db"] > -1.0:
        issues.append(f"True peak {peaks['true_peak_db']} dBTP exceeds -1 dBTP ceiling")
    if clipping["has_clipping"]:
        issues.append(f"Clipping detected: {clipping['clipped_samples']} samples")

    return {
        "integrated_lufs": loudness["integrated_lufs"],
        "short_term_lufs": loudness["short_term_lufs"],
        "momentary_lufs": loudness["momentary_lufs"],
        "true_peak_dbtp": peaks["true_peak_db"],
        "peak_db": peaks["peak_db"],
        "rms_db": rms_db,
        "plr": plr,
        "lra": lra,
        "psr": psr,
        "dynamic_range": dynamic_range,
        "has_clipping": clipping["has_clipping"],
        "quality_assessment": issues if issues else ["All mastering metrics within acceptable range"],
    }


def get_dynamic_range(audio: np.ndarray, sr: int = 44100) -> float:  # noqa: ARG001
    """Calculate dynamic range as crest factor (peak-to-RMS ratio in dB).

    Higher = more dynamic. Typical values:
    - Heavily compressed: 3-6 dB
    - Normal mix: 10-14 dB
    - Classical/acoustic: 15-20+ dB

    Args:
        audio: Audio samples.
        sr: Sample rate.

    Returns:
        Crest factor in dB.
    """
    mono = _to_mono(audio)
    peak = float(np.max(np.abs(mono)))
    rms = float(np.sqrt(np.mean(mono ** 2)))

    if rms <= 0 or peak <= 0:
        return 0.0

    return round(20.0 * np.log10(peak / rms), 1)
