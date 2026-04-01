"""FFT spectral analysis, frequency balance, resonance detection, mix diagnosis."""

from typing import Any

import numpy as np
from scipy import signal as scipy_signal

from src.shared.logger import get_logger

logger = get_logger(__name__)

# Frequency band boundaries (Hz) — standard mixing bands
FREQ_BANDS: dict[str, tuple[float, float]] = {
    "sub": (20.0, 60.0),
    "low": (60.0, 250.0),
    "low_mid": (250.0, 500.0),
    "mid": (500.0, 2000.0),
    "high_mid": (2000.0, 4000.0),
    "high": (4000.0, 12000.0),
    "air": (12000.0, 20000.0),
}

# Simplified 5-band version for backward compatibility
FREQ_BANDS_5: dict[str, tuple[float, float]] = {
    "sub": (20.0, 60.0),
    "low": (60.0, 250.0),
    "mid": (250.0, 4000.0),
    "high": (4000.0, 12000.0),
    "air": (12000.0, 20000.0),
}

# Reference profiles for genre-aware mix diagnosis (dB relative to total power)
# These represent typical well-mixed tracks in each genre
GENRE_PROFILES: dict[str, dict[str, float]] = {
    "rnb": {"sub": -8.0, "low": -4.5, "low_mid": -6.0, "mid": -5.0, "high_mid": -8.0, "high": -10.0, "air": -18.0},
    "pop": {"sub": -9.0, "low": -5.0, "low_mid": -6.5, "mid": -5.0, "high_mid": -7.5, "high": -9.0, "air": -16.0},
    "hiphop": {"sub": -6.0, "low": -4.0, "low_mid": -6.5, "mid": -5.5, "high_mid": -8.5, "high": -10.5, "air": -18.0},
    "edm": {"sub": -5.5, "low": -4.0, "low_mid": -7.0, "mid": -6.0, "high_mid": -7.0, "high": -9.0, "air": -15.0},
    "rock": {"sub": -10.0, "low": -5.0, "low_mid": -5.5, "mid": -4.5, "high_mid": -6.5, "high": -8.5, "air": -16.0},
    "drill": {"sub": -6.5, "low": -4.5, "low_mid": -7.0, "mid": -6.0, "high_mid": -7.5, "high": -9.5, "air": -17.0},
    "house": {"sub": -5.0, "low": -4.0, "low_mid": -7.5, "mid": -6.0, "high_mid": -7.0, "high": -8.5, "air": -14.0},
    "afrobeats": {"sub": -8.0, "low": -4.5, "low_mid": -5.5, "mid": -4.5, "high_mid": -7.0, "high": -9.0, "air": -16.0},
    "lofi": {"sub": -9.0, "low": -5.0, "low_mid": -5.0, "mid": -5.5, "high_mid": -8.5, "high": -11.0, "air": -20.0},
    "reggaeton": {
        "sub": -6.0, "low": -4.0, "low_mid": -6.0, "mid": -5.5,
        "high_mid": -8.0, "high": -10.0, "air": -17.0,
    },
    "dark_rnb": {"sub": -7.0, "low": -4.0, "low_mid": -6.5, "mid": -5.5, "high_mid": -8.5, "high": -11.0, "air": -19.0},
    "neo_soul": {"sub": -8.5, "low": -4.5, "low_mid": -5.5, "mid": -4.5, "high_mid": -7.5, "high": -9.5, "air": -17.0},
    "trap": {"sub": -5.5, "low": -4.0, "low_mid": -7.0, "mid": -6.0, "high_mid": -8.0, "high": -10.0, "air": -17.5},
}


def _to_mono(audio: np.ndarray) -> np.ndarray:
    """Convert stereo to mono by averaging channels."""
    if audio.ndim == 2:
        return np.mean(audio, axis=1)
    return audio


def _power_to_db(power: float, ref: float = 1.0) -> float:
    """Convert power to decibels, clamped to -120 dB floor."""
    if power <= 0:
        return -120.0
    return max(-120.0, 10.0 * np.log10(power / ref))


def analyze_spectrum(
    audio_data: np.ndarray,
    sr: int = 44100,
    n_fft: int = 4096,
) -> dict[str, Any]:
    """Compute averaged FFT spectrum of entire audio using Welch's method.

    Args:
        audio_data: Audio samples (mono or stereo).
        sr: Sample rate in Hz.
        n_fft: FFT window size (also used as nperseg for Welch).

    Returns:
        Dict with 'frequencies' (Hz), 'magnitudes_db' (dB), 'n_fft',
        'sample_rate', 'duration_sec'.
    """
    mono = _to_mono(audio_data)

    # Use Welch's method to average spectrum over entire audio
    freqs, psd = scipy_signal.welch(mono, fs=sr, nperseg=min(len(mono), n_fft))

    # Convert PSD to magnitude-like scale in dB (relative to max)
    max_psd = np.max(psd) if np.max(psd) > 0 else 1.0
    magnitudes_db = 10.0 * np.log10(psd / max_psd + 1e-10)

    return {
        "frequencies": freqs.tolist(),
        "magnitudes_db": magnitudes_db.tolist(),
        "n_fft": n_fft,
        "sample_rate": sr,
        "duration_sec": round(len(mono) / sr, 2),
    }


def get_frequency_balance(
    audio_data: np.ndarray,
    sr: int = 44100,
    n_fft: int = 4096,
    detailed: bool = False,
) -> dict[str, float]:
    """Analyze frequency balance across mixing bands.

    Args:
        audio_data: Audio samples.
        sr: Sample rate.
        n_fft: FFT window size.
        detailed: If True, use 7-band split (sub/low/low_mid/mid/high_mid/high/air).
                  If False, use classic 5-band (sub/low/mid/high/air).

    Returns:
        Dict mapping band names to average power in dB relative to total.
    """
    mono = _to_mono(audio_data)
    bands = FREQ_BANDS if detailed else FREQ_BANDS_5

    # Use Welch's method for averaged spectrum (more stable than single FFT)
    freqs, psd = scipy_signal.welch(mono, fs=sr, nperseg=min(len(mono), n_fft))

    total_power = np.sum(psd)
    if total_power == 0:
        return {band: -120.0 for band in bands}

    balance: dict[str, float] = {}
    for band_name, (low_hz, high_hz) in bands.items():
        mask = (freqs >= low_hz) & (freqs < high_hz)
        band_power = float(np.sum(psd[mask]))
        balance[band_name] = round(_power_to_db(band_power, total_power), 1)

    return balance


def detect_resonances(
    audio_data: np.ndarray,
    sr: int = 44100,
    n_fft: int = 4096,
    threshold_db: float = 6.0,
    min_freq: float = 50.0,
    max_freq: float = 16000.0,
) -> list[dict[str, float]]:
    """Detect resonant frequency peaks in audio.

    Finds peaks that are significantly louder than surrounding frequencies.

    Args:
        audio_data: Audio samples.
        sr: Sample rate.
        n_fft: FFT window size.
        threshold_db: Minimum prominence in dB for a peak.
        min_freq: Minimum frequency to consider.
        max_freq: Maximum frequency to consider.

    Returns:
        List of dicts: {frequency_hz, magnitude_db, prominence_db}.
    """
    mono = _to_mono(audio_data)

    freqs, psd = scipy_signal.welch(mono, fs=sr, nperseg=min(len(mono), n_fft))

    # Convert to dB
    psd_db = 10.0 * np.log10(psd + 1e-10)

    # Frequency range mask
    freq_mask = (freqs >= min_freq) & (freqs <= max_freq)
    masked_indices = np.where(freq_mask)[0]

    if len(masked_indices) == 0:
        return []

    # Find peaks in the masked region
    peaks, properties = scipy_signal.find_peaks(
        psd_db[masked_indices],
        prominence=threshold_db,
    )

    resonances: list[dict[str, float]] = []
    for i, peak_idx in enumerate(peaks):
        actual_idx = masked_indices[peak_idx]
        resonances.append({
            "frequency_hz": round(float(freqs[actual_idx]), 1),
            "magnitude_db": round(float(psd_db[actual_idx]), 1),
            "prominence_db": round(float(properties["prominences"][i]), 1),
        })

    # Sort by prominence (most resonant first)
    resonances.sort(key=lambda r: r["prominence_db"], reverse=True)

    return resonances


def get_spectral_features(
    audio_data: np.ndarray,
    sr: int = 44100,
    n_fft: int = 4096,
) -> dict[str, float]:
    """Compute spectral features: centroid, bandwidth, rolloff, flatness.

    Args:
        audio_data: Audio samples.
        sr: Sample rate.
        n_fft: FFT window size.

    Returns:
        Dict with spectral features in Hz (centroid, bandwidth, rolloff)
        and unitless (flatness 0.0–1.0).
    """
    mono = _to_mono(audio_data)

    # Compute magnitude spectrum
    window = np.hanning(min(len(mono), n_fft))
    segment = mono[:len(window)] * window
    fft_result = np.fft.rfft(segment, n=n_fft)
    magnitudes = np.abs(fft_result)
    freqs = np.fft.rfftfreq(n_fft, d=1.0 / sr)

    total_energy = float(np.sum(magnitudes))
    if total_energy == 0:
        return {"centroid_hz": 0.0, "bandwidth_hz": 0.0, "rolloff_hz": 0.0, "flatness": 0.0}

    # Spectral centroid: weighted average frequency
    centroid = float(np.sum(freqs * magnitudes) / total_energy)

    # Spectral bandwidth: weighted standard deviation around centroid
    bandwidth = float(np.sqrt(np.sum(((freqs - centroid) ** 2) * magnitudes) / total_energy))

    # Spectral rolloff: frequency below which 85% of energy is concentrated
    cumulative = np.cumsum(magnitudes)
    rolloff_idx = int(np.searchsorted(cumulative, 0.85 * total_energy))
    rolloff = float(freqs[min(rolloff_idx, len(freqs) - 1)])

    # Spectral flatness: geometric mean / arithmetic mean (0=tonal, 1=noise)
    mag_positive = magnitudes[magnitudes > 0]
    if len(mag_positive) > 0:
        log_mean = float(np.mean(np.log(mag_positive + 1e-10)))
        geo_mean = float(np.exp(log_mean))
        arith_mean = float(np.mean(mag_positive))
        flatness = geo_mean / arith_mean if arith_mean > 0 else 0.0
    else:
        flatness = 0.0

    return {
        "centroid_hz": round(centroid, 1),
        "bandwidth_hz": round(bandwidth, 1),
        "rolloff_hz": round(rolloff, 1),
        "flatness": round(min(1.0, max(0.0, flatness)), 4),
    }


def analyze_spectrum_over_time(
    audio_data: np.ndarray,
    sr: int = 44100,
    n_fft: int = 4096,
    segment_sec: float = 2.0,
) -> list[dict[str, Any]]:
    """Analyze frequency balance in time segments across the audio.

    Splits audio into segments and computes 7-band balance for each,
    allowing detection of spectral changes over time (e.g., bass buildup
    to chorus, high-frequency drop after FX).

    Args:
        audio_data: Audio samples (mono or stereo).
        sr: Sample rate.
        n_fft: FFT window size.
        segment_sec: Duration of each segment in seconds.

    Returns:
        List of dicts, one per segment:
        {time_start, time_end, balance: {sub, low, low_mid, mid, high_mid, high, air}}.
    """
    mono = _to_mono(audio_data)
    segment_samples = int(sr * segment_sec)

    if segment_samples < n_fft:
        segment_samples = n_fft

    results: list[dict[str, Any]] = []
    offset = 0

    while offset < len(mono):
        end = min(offset + segment_samples, len(mono))
        chunk = mono[offset:end]

        # Skip very short trailing chunks
        if len(chunk) < n_fft // 2:
            break

        balance = get_frequency_balance(chunk, sr, n_fft, detailed=True)
        results.append({
            "time_start": round(offset / sr, 2),
            "time_end": round(end / sr, 2),
            "balance": balance,
        })
        offset = end

    return results


def diagnose_mix_balance(
    audio_data: np.ndarray,
    sr: int = 44100,
    genre: str = "rnb",
    n_fft: int = 4096,
) -> dict[str, Any]:
    """Compare mix frequency balance against a genre reference profile.

    Returns human-readable issues and per-band deviation from the
    reference, helping Claude provide actionable mixing advice.

    Args:
        audio_data: Audio samples.
        sr: Sample rate.
        genre: Reference genre profile ('rnb', 'pop', 'hiphop', 'edm', 'rock').
        n_fft: FFT window size.

    Returns:
        Dict with 'genre', 'balance' (actual), 'reference' (target),
        'deviations' (per-band dB difference), 'issues' (list of problem strings).
    """
    profile = GENRE_PROFILES.get(genre, GENRE_PROFILES["rnb"])
    balance = get_frequency_balance(audio_data, sr, n_fft, detailed=True)

    deviations: dict[str, float] = {}
    issues: list[str] = []

    for band in FREQ_BANDS:
        actual = balance.get(band, -120.0)
        ref = profile.get(band, -10.0)
        dev = round(actual - ref, 1)
        deviations[band] = dev

        # Flag significant deviations (> 3 dB)
        if actual <= -120.0:
            continue  # silence band, skip

        band_label = band.replace("_", " ")
        if dev > 4.0:
            issues.append(f"Too much {band_label} (+{dev} dB vs reference)")
        elif dev > 2.5:
            issues.append(f"Slightly hot {band_label} (+{dev} dB vs reference)")
        elif dev < -4.0:
            issues.append(f"Lacking {band_label} ({dev} dB vs reference)")
        elif dev < -2.5:
            issues.append(f"Slightly thin {band_label} ({dev} dB vs reference)")

    # Detect muddy range (200-500 Hz too loud relative to 1k-4k)
    low_mid_db = balance.get("low_mid", -120.0)
    mid_db = balance.get("mid", -120.0)
    if low_mid_db > mid_db + 3.0 and low_mid_db > -100.0:
        diff = round(low_mid_db - mid_db, 1)
        issues.append(f"Muddy low-mids: 250-500 Hz is {diff} dB above mids — cut around 300-400 Hz")

    # Detect harsh range (2k-4k too loud)
    high_mid_db = balance.get("high_mid", -120.0)
    if high_mid_db > mid_db + 2.0 and high_mid_db > -100.0:
        diff = round(high_mid_db - mid_db, 1)
        issues.append(f"Harsh high-mids: 2-4 kHz is {diff} dB above mids — de-ess or gentle cut")

    return {
        "genre": genre,
        "balance": balance,
        "reference": profile,
        "deviations": deviations,
        "issues": issues if issues else ["Mix balance looks good for this genre"],
    }
