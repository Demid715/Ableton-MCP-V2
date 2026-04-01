"""Audio capture via VB-Audio Virtual Cable (WASAPI/sounddevice).

Captures audio output from Ableton Live through a virtual audio cable.
Falls back to any available input device if VB-Audio is not installed.
"""

from typing import Any

import numpy as np
import sounddevice as sd

from src.shared.logger import get_logger

logger = get_logger(__name__)

# Constraints
MAX_DURATION_SEC = 30
DEFAULT_SAMPLE_RATE = 44100
DEFAULT_CHANNELS = 2

# VB-Audio device name patterns (case-insensitive matching)
VBCABLE_PATTERNS = ["vb-audio", "cable output", "virtual cable"]


class AudioCaptureError(Exception):
    """Raised when audio capture fails."""


class AudioCapture:
    """Capture audio from system devices via sounddevice."""

    def __init__(
        self,
        sample_rate: int = DEFAULT_SAMPLE_RATE,
        channels: int = DEFAULT_CHANNELS,
    ) -> None:
        self._sample_rate = sample_rate
        self._channels = channels

    def list_audio_devices(self) -> list[dict[str, Any]]:
        """List all available audio input devices.

        Returns:
            List of dicts: {id, name, channels, sample_rate, is_vbcable}.
        """
        devices: list[dict[str, Any]] = []
        try:
            all_devs = sd.query_devices()
        except Exception as e:
            logger.error("Failed to query audio devices: %s", e)
            return devices

        dev_list = all_devs if isinstance(all_devs, list) else [all_devs]

        for i, dev in enumerate(dev_list):
            if dev["max_input_channels"] > 0:
                name = str(dev["name"])
                devices.append({
                    "id": i,
                    "name": name,
                    "channels": dev["max_input_channels"],
                    "sample_rate": dev["default_samplerate"],
                    "is_vbcable": self._is_vbcable(name),
                })

        return devices

    def find_vbcable_device(self) -> dict[str, Any] | None:
        """Find VB-Audio Virtual Cable input device.

        Returns:
            Device dict if found, None otherwise.
        """
        devices = self.list_audio_devices()
        for dev in devices:
            if dev["is_vbcable"]:
                logger.info("Found VB-Audio device: [%d] %s", dev["id"], dev["name"])
                return dev
        return None

    def capture_audio(
        self,
        duration_sec: float,
        device_name: str | None = None,
        device_id: int | None = None,
    ) -> np.ndarray:
        """Capture audio from a device.

        Records after Ableton playback is stopped (not real-time streaming).

        Args:
            duration_sec: Duration to record (max 30 sec for RAM protection).
            device_name: Device name substring to match. If None, tries VB-Audio first.
            device_id: Explicit device index. Takes precedence over device_name.

        Returns:
            numpy array of shape (samples, channels), dtype float32.

        Raises:
            AudioCaptureError: If capture fails or no suitable device found.
        """
        # RAM protection
        if duration_sec <= 0:
            raise AudioCaptureError("Duration must be positive")
        if duration_sec > MAX_DURATION_SEC:
            raise AudioCaptureError(
                f"Duration {duration_sec}s exceeds maximum {MAX_DURATION_SEC}s (RAM protection). "
                f"Max memory: ~{MAX_DURATION_SEC * self._sample_rate * self._channels * 4 / 1024 / 1024:.0f} MB"
            )

        # Resolve device
        resolved_id = self._resolve_device(device_name, device_id)

        # Calculate frames
        frames = int(duration_sec * self._sample_rate)

        logger.info(
            "Capturing %d frames (%.1fs) from device %s at %d Hz",
            frames, duration_sec, resolved_id, self._sample_rate,
        )

        try:
            recording = sd.rec(
                frames=frames,
                samplerate=self._sample_rate,
                channels=self._channels,
                dtype="float32",
                device=resolved_id,
            )
            sd.wait()  # Block until recording is done
        except Exception as e:
            raise AudioCaptureError(f"Recording failed: {e}") from e

        logger.info("Captured %d samples, shape=%s", len(recording), recording.shape)
        return recording

    def _resolve_device(
        self,
        device_name: str | None,
        device_id: int | None,
    ) -> int | str:
        """Resolve device to an ID for sounddevice.

        Priority: device_id > device_name > VB-Audio auto-detect > default input.
        """
        if device_id is not None:
            return device_id

        if device_name is not None:
            devices = self.list_audio_devices()
            name_lower = device_name.lower()
            for dev in devices:
                if name_lower in dev["name"].lower():
                    return dev["id"]
            raise AudioCaptureError(
                f"Device '{device_name}' not found. "
                f"Available: {[d['name'] for d in devices]}"
            )

        # Try VB-Audio auto-detect
        vb = self.find_vbcable_device()
        if vb is not None:
            return vb["id"]

        # Fall back to default input
        default_dev = sd.default.device[0]  # type: ignore[index]
        if default_dev is not None and default_dev >= 0:
            logger.warning(
                "VB-Audio Virtual Cable not found. Using default input device. "
                "Install VB-Audio from https://vb-audio.com/Cable/ for Ableton audio capture."
            )
            return int(default_dev)

        raise AudioCaptureError(
            "No audio input device found. "
            "Install VB-Audio Virtual Cable from https://vb-audio.com/Cable/"
        )

    @staticmethod
    def _is_vbcable(name: str) -> bool:
        """Check if device name matches VB-Audio patterns."""
        name_lower = name.lower()
        return any(pattern in name_lower for pattern in VBCABLE_PATTERNS)
