"""Transport controls: play, stop, record, tempo."""

from typing import Any

from src.ableton_control.osc_client import AbletonOSCClient
from src.shared.logger import get_logger

logger = get_logger(__name__)


class TransportController:
    """Controls Ableton Live transport via OSC."""

    def __init__(self, osc: AbletonOSCClient) -> None:
        self._osc = osc

    async def play(self) -> None:
        """Start playback."""
        self._osc.send("/live/song/start_playing")
        logger.info("Transport: play")

    async def stop(self) -> None:
        """Stop playback."""
        self._osc.send("/live/song/stop_playing")
        logger.info("Transport: stop")

    async def record(self) -> None:
        """Toggle record mode."""
        self._osc.send("/live/song/set/record_mode", 1)
        logger.info("Transport: record on")

    async def stop_record(self) -> None:
        """Disable record mode."""
        self._osc.send("/live/song/set/record_mode", 0)
        logger.info("Transport: record off")

    async def set_tempo(self, bpm: float) -> None:
        """Set song tempo.

        Args:
            bpm: Tempo in BPM (20.0–999.0).

        Raises:
            ValueError: If BPM out of range.
        """
        if not 20.0 <= bpm <= 999.0:
            raise ValueError(f"BPM must be 20.0–999.0, got {bpm}")
        self._osc.send("/live/song/set/tempo", bpm)
        logger.info("Transport: tempo set to %.1f BPM", bpm)

    async def get_tempo(self) -> float:
        """Get current song tempo.

        Returns:
            Current BPM as float.
        """
        result = await self._osc.query("/live/song/get/tempo")
        return float(result[0])

    async def set_time_signature(self, numerator: int, denominator: int) -> None:
        """Set time signature.

        Args:
            numerator: Beats per bar (e.g., 4 for 4/4).
            denominator: Beat value (e.g., 4 for quarter note).
        """
        self._osc.send("/live/song/set/signature_numerator", numerator)
        self._osc.send("/live/song/set/signature_denominator", denominator)
        logger.info("Transport: time signature set to %d/%d", numerator, denominator)

    async def get_transport_state(self) -> dict[str, Any]:
        """Get full transport state.

        Returns:
            Dict with: is_playing, is_recording, tempo, current_time, signature_numerator, signature_denominator.
        """
        tempo = await self._osc.query("/live/song/get/tempo")
        is_playing = await self._osc.query("/live/song/get/is_playing")
        current_time = await self._osc.query("/live/song/get/current_song_time")
        sig_num = await self._osc.query("/live/song/get/signature_numerator")
        sig_den = await self._osc.query("/live/song/get/signature_denominator")
        record_mode = await self._osc.query("/live/song/get/record_mode")

        return {
            "is_playing": bool(is_playing[0]) if is_playing else False,
            "is_recording": bool(record_mode[0]) if record_mode else False,
            "tempo": float(tempo[0]) if tempo else 120.0,
            "current_time": float(current_time[0]) if current_time else 0.0,
            "signature_numerator": int(sig_num[0]) if sig_num else 4,
            "signature_denominator": int(sig_den[0]) if sig_den else 4,
        }
