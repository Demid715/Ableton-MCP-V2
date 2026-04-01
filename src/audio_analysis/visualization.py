"""Spectrogram and waveform generation as base64 PNG."""

import base64
import io

import librosa
import matplotlib
import matplotlib.pyplot as plt
import numpy as np

from src.shared.logger import get_logger

matplotlib.use("Agg")  # Non-interactive backend

logger = get_logger(__name__)

# Compact defaults
FIG_WIDTH = 8
FIG_HEIGHT = 3
DPI = 100
MAX_IMAGE_BYTES = 100_000  # 100 KB target


def _to_mono(audio: np.ndarray) -> np.ndarray:
    if audio.ndim == 2:
        return np.mean(audio, axis=1)
    return audio


def _fig_to_base64(fig: plt.Figure) -> str:
    """Convert matplotlib figure to base64-encoded PNG string."""
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=DPI, bbox_inches="tight", pad_inches=0.1)
    plt.close(fig)
    buf.seek(0)
    data = buf.getvalue()
    logger.debug("Generated image: %d bytes", len(data))
    return base64.b64encode(data).decode("utf-8")


def generate_spectrogram(
    audio: np.ndarray,
    sr: int = 44100,
    n_fft: int = 2048,
    hop_length: int = 512,
    title: str = "Spectrogram",
) -> str:
    """Generate a mel spectrogram as base64 PNG.

    Args:
        audio: Audio samples (mono or stereo).
        sr: Sample rate.
        n_fft: FFT window size.
        hop_length: Hop length for STFT.
        title: Plot title.

    Returns:
        Base64-encoded PNG string.
    """
    mono = _to_mono(audio).astype(np.float32)

    # Compute mel spectrogram
    S = librosa.feature.melspectrogram(y=mono, sr=sr, n_fft=n_fft, hop_length=hop_length)
    S_db = librosa.power_to_db(S, ref=np.max(S))

    fig, ax = plt.subplots(1, 1, figsize=(FIG_WIDTH, FIG_HEIGHT))
    img = librosa.display.specshow(S_db, sr=sr, hop_length=hop_length, x_axis="time", y_axis="mel", ax=ax)
    fig.colorbar(img, ax=ax, format="%+.0f dB", pad=0.02)
    ax.set_title(title, fontsize=10)
    ax.set_xlabel("Time (s)", fontsize=8)
    ax.set_ylabel("Hz", fontsize=8)
    ax.tick_params(labelsize=7)

    return _fig_to_base64(fig)


def generate_waveform(
    audio: np.ndarray,
    sr: int = 44100,
    title: str = "Waveform",
) -> str:
    """Generate a waveform plot as base64 PNG.

    Args:
        audio: Audio samples (mono or stereo).
        sr: Sample rate.
        title: Plot title.

    Returns:
        Base64-encoded PNG string.
    """
    mono = _to_mono(audio).astype(np.float32)
    duration = len(mono) / sr
    times = np.linspace(0, duration, len(mono))

    fig, ax = plt.subplots(1, 1, figsize=(FIG_WIDTH, FIG_HEIGHT))
    ax.plot(times, mono, linewidth=0.3, color="#2196F3")
    ax.set_title(title, fontsize=10)
    ax.set_xlabel("Time (s)", fontsize=8)
    ax.set_ylabel("Amplitude", fontsize=8)
    ax.set_xlim(0, duration)
    ax.set_ylim(-1.1, 1.1)
    ax.tick_params(labelsize=7)
    ax.grid(True, alpha=0.3)

    return _fig_to_base64(fig)
