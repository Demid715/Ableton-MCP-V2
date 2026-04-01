"""Phase analysis, stereo width, before/after comparison."""

from typing import Any

import numpy as np

from src.audio_analysis.loudness import measure_loudness, measure_peak, measure_rms
from src.audio_analysis.spectrum import get_frequency_balance
from src.shared.logger import get_logger

logger = get_logger(__name__)


def check_phase_issues(audio: np.ndarray, sr: int = 44100) -> dict[str, Any]:  # noqa: ARG001
    """Check for phase issues in stereo audio.

    Measures correlation between left and right channels.
    Values near +1 = mono-compatible, near 0 = wide, near -1 = phase-cancelled.

    Args:
        audio: Stereo audio (samples, 2). Mono returns correlation=1.0.
        sr: Sample rate (unused, for API consistency).

    Returns:
        Dict with correlation (-1.0 to 1.0) and has_issues flag.
    """
    if audio.ndim == 1 or audio.shape[1] < 2:
        return {"correlation": 1.0, "has_issues": False}

    left = audio[:, 0].astype(np.float64)
    right = audio[:, 1].astype(np.float64)

    # Pearson correlation
    left_norm = left - np.mean(left)
    right_norm = right - np.mean(right)

    denom = float(np.sqrt(np.sum(left_norm ** 2) * np.sum(right_norm ** 2)))
    if denom == 0:
        return {"correlation": 1.0, "has_issues": False}

    correlation = float(np.sum(left_norm * right_norm) / denom)
    correlation = round(max(-1.0, min(1.0, correlation)), 3)

    # Phase issues: correlation below 0.3 is concerning, below 0 is problematic
    has_issues = correlation < 0.3

    return {"correlation": correlation, "has_issues": has_issues}


def measure_stereo_width(audio: np.ndarray, sr: int = 44100) -> float:  # noqa: ARG001
    """Measure stereo width as percentage (0% = mono, 100% = full stereo).

    Based on Mid/Side energy ratio.

    Args:
        audio: Stereo audio (samples, 2). Mono returns 0%.
        sr: Sample rate (unused, for API consistency).

    Returns:
        Stereo width percentage (0.0–100.0).
    """
    if audio.ndim == 1 or audio.shape[1] < 2:
        return 0.0

    left = audio[:, 0].astype(np.float64)
    right = audio[:, 1].astype(np.float64)

    mid = (left + right) / 2.0
    side = (left - right) / 2.0

    mid_energy = float(np.sum(mid ** 2))
    side_energy = float(np.sum(side ** 2))

    total = mid_energy + side_energy
    if total == 0:
        return 0.0

    width = (side_energy / total) * 100.0
    return round(min(100.0, max(0.0, width)), 1)


def compare_before_after(
    audio_before: np.ndarray,
    audio_after: np.ndarray,
    sr: int = 44100,
) -> dict[str, Any]:
    """Compare two audio signals (e.g., before/after processing).

    Args:
        audio_before: Original audio.
        audio_after: Processed audio.
        sr: Sample rate.

    Returns:
        Dict with differences in loudness (LUFS), RMS, peak, frequency balance,
        and phase correlation.
    """
    # Loudness comparison
    lufs_before = measure_loudness(audio_before, sr)
    lufs_after = measure_loudness(audio_after, sr)

    rms_before = measure_rms(audio_before, sr)
    rms_after = measure_rms(audio_after, sr)

    peak_before = measure_peak(audio_before, sr)
    peak_after = measure_peak(audio_after, sr)

    # Frequency balance
    balance_before = get_frequency_balance(audio_before, sr)
    balance_after = get_frequency_balance(audio_after, sr)
    balance_diff = {
        band: round(balance_after[band] - balance_before[band], 1)
        for band in balance_before
    }

    # Phase
    phase_before = check_phase_issues(audio_before, sr)
    phase_after = check_phase_issues(audio_after, sr)

    return {
        "lufs_diff": round(lufs_after["integrated_lufs"] - lufs_before["integrated_lufs"], 1),
        "rms_diff_db": round(rms_after - rms_before, 1),
        "peak_diff_db": round(peak_after["peak_db"] - peak_before["peak_db"], 1),
        "frequency_balance_diff": balance_diff,
        "phase_before": phase_before["correlation"],
        "phase_after": phase_after["correlation"],
    }
