"""Audio Analysis MCP Server — capture and analyze audio from Ableton.

Combines all audio analysis modules (capture, spectrum, loudness, rhythm,
pitch, quality, audio-to-MIDI, visualization) into a single MCP server.
"""

from typing import Any

import numpy as np
from mcp.server.fastmcp import FastMCP

from src.audio_analysis.audio_to_midi import (
    audio_to_midi_simple,
    quantize_notes,
    seconds_to_beats,
    shift_octave,
)
from src.audio_analysis.capture import AudioCapture, AudioCaptureError
from src.audio_analysis.loudness import (
    detect_clipping as _detect_clipping,
)
from src.audio_analysis.loudness import (
    get_dynamic_range as _get_dynamic_range,
)
from src.audio_analysis.loudness import (
    get_mastering_metrics as _get_mastering_metrics,
)
from src.audio_analysis.loudness import (
    measure_loudness as _measure_loudness,
)
from src.audio_analysis.loudness import (
    measure_lra as _measure_lra,
)
from src.audio_analysis.loudness import (
    measure_peak as _measure_peak,
)
from src.audio_analysis.loudness import (
    measure_plr as _measure_plr,
)
from src.audio_analysis.loudness import (
    measure_psr as _measure_psr,
)
from src.audio_analysis.loudness import (
    measure_rms as _measure_rms,
)
from src.audio_analysis.pitch import (
    detect_chords as _detect_chords,
)
from src.audio_analysis.pitch import (
    detect_key as _detect_key,
)
from src.audio_analysis.pitch import (
    detect_scale as _detect_scale,
)
from src.audio_analysis.pitch import (
    estimate_tuning as _estimate_tuning,
)
from src.audio_analysis.pitch import (
    track_pitch as _track_pitch,
)
from src.audio_analysis.quality import (
    check_phase_issues as _check_phase_issues,
)
from src.audio_analysis.quality import (
    compare_before_after as _compare_before_after,
)
from src.audio_analysis.quality import (
    measure_stereo_width as _measure_stereo_width,
)
from src.audio_analysis.rhythm import (
    detect_beats as _detect_beats,
)
from src.audio_analysis.rhythm import (
    detect_onsets as _detect_onsets,
)
from src.audio_analysis.rhythm import (
    detect_tempo as _detect_tempo,
)
from src.audio_analysis.spectrum import (
    analyze_spectrum as _analyze_spectrum,
)
from src.audio_analysis.spectrum import (
    analyze_spectrum_over_time as _analyze_spectrum_over_time,
)
from src.audio_analysis.spectrum import (
    detect_resonances as _detect_resonances,
)
from src.audio_analysis.spectrum import (
    diagnose_mix_balance as _diagnose_mix_balance,
)
from src.audio_analysis.spectrum import (
    get_frequency_balance as _get_frequency_balance,
)
from src.audio_analysis.spectrum import (
    get_spectral_features as _get_spectral_features,
)
from src.audio_analysis.visualization import (
    generate_spectrogram as _generate_spectrogram,
)
from src.audio_analysis.visualization import (
    generate_waveform as _generate_waveform,
)
from src.shared.logger import get_logger

logger = get_logger(__name__)

mcp = FastMCP("Audio Analysis")

_capture = AudioCapture()

# In-memory buffer for captured audio (last capture)
_audio_buffer: dict[str, Any] = {"data": None, "sr": 44100}

# "Before" buffer for compare_before_after workflow
_before_buffer: dict[str, Any] = {"data": None, "sr": 44100}


def _get_audio() -> np.ndarray:
    """Get last captured audio or raise error."""
    if _audio_buffer["data"] is None:
        raise AudioCaptureError("No audio captured yet. Use capture_audio first.")
    return _audio_buffer["data"]


# ──────────────────────── Capture ────────────────────────


@mcp.tool()
async def list_audio_devices() -> list[dict]:
    """List available audio input devices."""
    return _capture.list_audio_devices()


@mcp.tool()
async def capture_audio(
    duration_sec: float = 5.0,
    device_name: str | None = None,
    device_id: int | None = None,
) -> Any:
    """Capture audio from an input device (max 30 sec). Auto-detects VB-Audio Virtual Cable."""
    try:
        audio = _capture.capture_audio(duration_sec, device_name, device_id)
        _audio_buffer["data"] = audio
        _audio_buffer["sr"] = _capture._sample_rate
        return {
            "status": "captured",
            "duration_sec": duration_sec,
            "samples": len(audio),
            "channels": audio.shape[1] if audio.ndim == 2 else 1,
            "sample_rate": _capture._sample_rate,
        }
    except AudioCaptureError as e:
        return {"error": str(e)}


# ──────────────────────── Spectrum ────────────────────────


@mcp.tool()
async def analyze_spectrum() -> Any:
    """Analyze frequency spectrum (FFT) of captured audio."""
    try:
        return _analyze_spectrum(_get_audio(), _audio_buffer["sr"])
    except AudioCaptureError as e:
        return {"error": str(e)}


@mcp.tool()
async def get_frequency_balance() -> Any:
    """Get frequency balance: sub/low/mid/high/air bands in dB."""
    try:
        return _get_frequency_balance(_get_audio(), _audio_buffer["sr"])
    except AudioCaptureError as e:
        return {"error": str(e)}


@mcp.tool()
async def detect_resonances(threshold_db: float = 6.0) -> Any:
    """Detect resonant frequency peaks in captured audio."""
    try:
        return _detect_resonances(_get_audio(), _audio_buffer["sr"], threshold_db=threshold_db)
    except AudioCaptureError as e:
        return {"error": str(e)}


@mcp.tool()
async def get_spectral_features() -> Any:
    """Get spectral features: centroid, bandwidth, rolloff, flatness."""
    try:
        return _get_spectral_features(_get_audio(), _audio_buffer["sr"])
    except AudioCaptureError as e:
        return {"error": str(e)}


@mcp.tool()
async def analyze_spectrum_over_time(segment_sec: float = 2.0) -> Any:
    """Analyze frequency balance over time (7-band per segment). Shows spectral changes."""
    try:
        return _analyze_spectrum_over_time(_get_audio(), _audio_buffer["sr"], segment_sec=segment_sec)
    except AudioCaptureError as e:
        return {"error": str(e)}


@mcp.tool()
async def diagnose_mix_balance(genre: str = "rnb") -> Any:
    """Compare mix balance to genre reference (rnb/pop/hiphop/edm/rock). Returns issues."""
    try:
        return _diagnose_mix_balance(_get_audio(), _audio_buffer["sr"], genre=genre)
    except AudioCaptureError as e:
        return {"error": str(e)}


# ──────────────────────── Loudness ────────────────────────


@mcp.tool()
async def measure_loudness() -> Any:
    """Measure loudness: integrated LUFS, short-term, momentary."""
    try:
        return _measure_loudness(_get_audio(), _audio_buffer["sr"])
    except AudioCaptureError as e:
        return {"error": str(e)}


@mcp.tool()
async def measure_rms() -> Any:
    """Measure RMS level in dBFS."""
    try:
        return {"rms_db": _measure_rms(_get_audio(), _audio_buffer["sr"])}
    except AudioCaptureError as e:
        return {"error": str(e)}


@mcp.tool()
async def measure_peak() -> Any:
    """Measure peak and true peak levels in dBFS."""
    try:
        return _measure_peak(_get_audio(), _audio_buffer["sr"])
    except AudioCaptureError as e:
        return {"error": str(e)}


@mcp.tool()
async def detect_clipping() -> Any:
    """Detect clipping in captured audio."""
    try:
        return _detect_clipping(_get_audio(), _audio_buffer["sr"])
    except AudioCaptureError as e:
        return {"error": str(e)}


@mcp.tool()
async def get_dynamic_range() -> Any:
    """Get dynamic range (crest factor) in dB."""
    try:
        return {"crest_factor_db": _get_dynamic_range(_get_audio(), _audio_buffer["sr"])}
    except AudioCaptureError as e:
        return {"error": str(e)}


@mcp.tool()
async def measure_plr() -> Any:
    """Measure Peak-to-Loudness Ratio (PLR). >12 dB = good dynamic range for mastering."""
    try:
        return {"plr_db": _measure_plr(_get_audio(), _audio_buffer["sr"])}
    except AudioCaptureError as e:
        return {"error": str(e)}


@mcp.tool()
async def measure_lra() -> Any:
    """Measure Loudness Range (LRA) — variation between soft and loud parts (EBU R128)."""
    try:
        return {"lra_lu": _measure_lra(_get_audio(), _audio_buffer["sr"])}
    except AudioCaptureError as e:
        return {"error": str(e)}


@mcp.tool()
async def measure_psr() -> Any:
    """Measure Peak-to-Short-term Ratio (PSR). Low PSR = over-compressed."""
    try:
        return {"psr_db": _measure_psr(_get_audio(), _audio_buffer["sr"])}
    except AudioCaptureError as e:
        return {"error": str(e)}


@mcp.tool()
async def get_mastering_metrics() -> Any:
    """Get comprehensive mastering metrics: LUFS, PLR, LRA, PSR + quality assessment."""
    try:
        return _get_mastering_metrics(_get_audio(), _audio_buffer["sr"])
    except AudioCaptureError as e:
        return {"error": str(e)}


# ──────────────────────── Rhythm ────────────────────────


@mcp.tool()
async def detect_tempo() -> Any:
    """Detect BPM of captured audio."""
    try:
        return {"bpm": _detect_tempo(_get_audio(), _audio_buffer["sr"])}
    except AudioCaptureError as e:
        return {"error": str(e)}


@mcp.tool()
async def detect_beats() -> Any:
    """Detect beat positions (timestamps in seconds)."""
    try:
        return {"beats": _detect_beats(_get_audio(), _audio_buffer["sr"])}
    except AudioCaptureError as e:
        return {"error": str(e)}


@mcp.tool()
async def detect_onsets() -> Any:
    """Detect onset positions (note/hit starts) in seconds."""
    try:
        return {"onsets": _detect_onsets(_get_audio(), _audio_buffer["sr"])}
    except AudioCaptureError as e:
        return {"error": str(e)}


# ──────────────────────── Pitch ────────────────────────


@mcp.tool()
async def detect_key() -> Any:
    """Detect musical key (e.g., C major, A minor) with confidence."""
    try:
        return _detect_key(_get_audio(), _audio_buffer["sr"])
    except AudioCaptureError as e:
        return {"error": str(e)}


@mcp.tool()
async def detect_chords() -> Any:
    """Detect chord progression over time."""
    try:
        return _detect_chords(_get_audio(), _audio_buffer["sr"])
    except AudioCaptureError as e:
        return {"error": str(e)}


@mcp.tool()
async def track_pitch() -> Any:
    """Track pitch (fundamental frequency) over time."""
    try:
        return _track_pitch(_get_audio(), _audio_buffer["sr"])
    except AudioCaptureError as e:
        return {"error": str(e)}


@mcp.tool()
async def detect_scale() -> Any:
    """Detect musical scale/mode (major, minor, dorian, mixolydian, etc.) with notes."""
    try:
        return _detect_scale(_get_audio(), _audio_buffer["sr"])
    except AudioCaptureError as e:
        return {"error": str(e)}


@mcp.tool()
async def estimate_tuning() -> Any:
    """Estimate tuning deviation from A440 in cents."""
    try:
        return {"tuning_cents": _estimate_tuning(_get_audio(), _audio_buffer["sr"])}
    except AudioCaptureError as e:
        return {"error": str(e)}


# ──────────────────────── Quality ────────────────────────


@mcp.tool()
async def check_phase_issues() -> Any:
    """Check stereo phase issues (correlation -1 to +1)."""
    try:
        return _check_phase_issues(_get_audio(), _audio_buffer["sr"])
    except AudioCaptureError as e:
        return {"error": str(e)}


@mcp.tool()
async def measure_stereo_width() -> Any:
    """Measure stereo width (0% mono to 100% full stereo)."""
    try:
        return {"stereo_width_percent": _measure_stereo_width(_get_audio(), _audio_buffer["sr"])}
    except AudioCaptureError as e:
        return {"error": str(e)}


@mcp.tool()
async def save_as_before() -> Any:
    """Save current captured audio as the 'before' snapshot for A/B comparison."""
    try:
        audio = _get_audio()
        _before_buffer["data"] = audio.copy()
        _before_buffer["sr"] = _audio_buffer["sr"]
        samples = len(audio) if audio.ndim == 1 else audio.shape[0]
        return {"status": "saved", "samples": samples}
    except AudioCaptureError as e:
        return {"error": str(e)}


@mcp.tool()
async def compare_before_after() -> Any:
    """Compare 'before' snapshot with current captured audio (after processing).

    Workflow: capture_audio -> save_as_before -> [apply processing] -> capture_audio -> compare_before_after.
    """
    try:
        if _before_buffer["data"] is None:
            return {"error": "No 'before' audio saved. Use save_as_before first."}
        after = _get_audio()
        return _compare_before_after(
            _before_buffer["data"], after, _before_buffer["sr"]
        )
    except AudioCaptureError as e:
        return {"error": str(e)}


# ──────────────────────── Conversion ────────────────────────


@mcp.tool()
async def audio_to_midi(
    bpm: float = 120.0,
    quantize_grid: str = "none",
    octave_shift: int = 0,
) -> Any:
    """Convert captured audio to MIDI notes. Returns notes in beats (not seconds).

    Args:
        bpm: Tempo for seconds-to-beats conversion.
        quantize_grid: Snap to grid ('1/4', '1/8', '1/16', '1/32', '1/8T', 'none').
        octave_shift: Shift notes up/down by N octaves (+1, -1, etc.).
    """
    try:
        notes = audio_to_midi_simple(_get_audio(), _audio_buffer["sr"])
        notes = seconds_to_beats(notes, bpm=bpm)
        if quantize_grid != "none":
            notes = quantize_notes(notes, grid=quantize_grid)
        if octave_shift != 0:
            notes = shift_octave(notes, octave_shift=octave_shift)
        return {"notes": notes, "bpm": bpm, "grid": quantize_grid, "count": len(notes)}
    except AudioCaptureError as e:
        return {"error": str(e)}


# ──────────────────────── Visualization ────────────────────────


@mcp.tool()
async def generate_spectrogram(title: str = "Spectrogram") -> Any:
    """Generate a spectrogram image (base64 PNG) of captured audio."""
    try:
        return {"image_base64": _generate_spectrogram(_get_audio(), _audio_buffer["sr"], title=title)}
    except AudioCaptureError as e:
        return {"error": str(e)}


@mcp.tool()
async def generate_waveform(title: str = "Waveform") -> Any:
    """Generate a waveform image (base64 PNG) of captured audio."""
    try:
        return {"image_base64": _generate_waveform(_get_audio(), _audio_buffer["sr"], title=title)}
    except AudioCaptureError as e:
        return {"error": str(e)}


# ──────────────────────── Main ────────────────────────


if __name__ == "__main__":
    logger.info("Starting Audio Analysis MCP Server...")
    logger.info("Tools registered: %d", len(mcp._tool_manager._tools))
    mcp.run(transport="stdio")
