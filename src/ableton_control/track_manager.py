"""Track CRUD operations and mixer controls."""

from typing import Any

from src.ableton_control.osc_client import AbletonOSCClient
from src.shared.logger import get_logger

logger = get_logger(__name__)


class TrackManager:
    """Manage Ableton Live tracks via OSC."""

    def __init__(self, osc: AbletonOSCClient) -> None:
        self._osc = osc

    async def list_tracks(self) -> list[dict[str, Any]]:
        """Get all tracks with their properties.

        Returns:
            List of dicts: {id, name, type, volume, pan, mute, solo, arm}
        """
        num_tracks_resp = await self._osc.query("/live/song/get/num_tracks")
        num_tracks = int(num_tracks_resp[0])

        tracks = []
        for i in range(num_tracks):
            name = await self._osc.query("/live/track/get/name", i)
            tracks.append({
                "id": i,
                "name": str(name[0]) if name else f"Track {i}",
            })

        return tracks

    async def create_midi_track(self, index: int = -1, name: str | None = None) -> int:
        """Create a new MIDI track.

        Args:
            index: Position to insert (-1 = end).
            name: Optional track name.

        Returns:
            Index of created track.
        """
        self._osc.send("/live/song/create_midi_track", index)
        logger.info("Created MIDI track at index %d", index)

        if name:
            # New track is at the end if index == -1
            num = await self._osc.query("/live/song/get/num_tracks")
            track_idx = int(num[0]) - 1 if index == -1 else index
            await self.rename_track(track_idx, name)
            return track_idx

        num = await self._osc.query("/live/song/get/num_tracks")
        return int(num[0]) - 1

    async def create_audio_track(self, index: int = -1, name: str | None = None) -> int:
        """Create a new audio track.

        Args:
            index: Position to insert (-1 = end).
            name: Optional track name.

        Returns:
            Index of created track.
        """
        self._osc.send("/live/song/create_audio_track", index)
        logger.info("Created audio track at index %d", index)

        if name:
            num = await self._osc.query("/live/song/get/num_tracks")
            track_idx = int(num[0]) - 1 if index == -1 else index
            await self.rename_track(track_idx, name)
            return track_idx

        num = await self._osc.query("/live/song/get/num_tracks")
        return int(num[0]) - 1

    async def create_return_track(self) -> int:
        """Create a new return track.

        Returns:
            Index of created return track.
        """
        self._osc.send("/live/song/create_return_track")
        logger.info("Created return track")
        num = await self._osc.query("/live/song/get/num_tracks")
        return int(num[0]) - 1

    async def delete_track(self, track_id: int) -> None:
        """Delete a track by index.

        Args:
            track_id: Track index to delete.
        """
        self._osc.send("/live/song/delete_track", track_id)
        logger.info("Deleted track %d", track_id)

    async def rename_track(self, track_id: int, name: str) -> None:
        """Rename a track.

        Args:
            track_id: Track index.
            name: New name.
        """
        self._osc.send("/live/track/set/name", track_id, name)
        logger.info("Renamed track %d to '%s'", track_id, name)

    async def set_track_volume(self, track_id: int, volume: float) -> None:
        """Set track volume.

        Args:
            track_id: Track index.
            volume: Volume level 0.0–1.0 (0.85 ≈ 0dB).
        """
        volume = max(0.0, min(1.0, volume))
        self._osc.send("/live/track/set/volume", track_id, volume)

    async def set_track_pan(self, track_id: int, pan: float) -> None:
        """Set track panning.

        Args:
            track_id: Track index.
            pan: Panning -1.0 (left) to +1.0 (right).
        """
        pan = max(-1.0, min(1.0, pan))
        self._osc.send("/live/track/set/panning", track_id, pan)

    async def mute_track(self, track_id: int, mute: bool = True) -> None:
        """Mute or unmute a track.

        Args:
            track_id: Track index.
            mute: True to mute, False to unmute.
        """
        self._osc.send("/live/track/set/mute", track_id, int(mute))

    async def solo_track(self, track_id: int, solo: bool = True) -> None:
        """Solo or unsolo a track.

        Args:
            track_id: Track index.
            solo: True to solo, False to unsolo.
        """
        self._osc.send("/live/track/set/solo", track_id, int(solo))

    async def arm_track(self, track_id: int, arm: bool = True) -> None:
        """Arm or disarm a track for recording.

        Args:
            track_id: Track index.
            arm: True to arm, False to disarm.
        """
        self._osc.send("/live/track/set/arm", track_id, int(arm))

    async def set_track_send(self, track_id: int, send_id: int, value: float) -> None:
        """Set send level for a track.

        Args:
            track_id: Track index.
            send_id: Send index (0 = Send A, 1 = Send B, etc.).
            value: Send level 0.0–1.0.
        """
        value = max(0.0, min(1.0, value))
        self._osc.send("/live/track/set/send", track_id, send_id, value)
