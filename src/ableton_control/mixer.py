"""Master mixer, scenes, and project info."""

from typing import Any

from src.ableton_control.osc_client import AbletonOSCClient
from src.shared.logger import get_logger

logger = get_logger(__name__)


class Mixer:
    """Master mixer controls, scene management, and project info via OSC."""

    def __init__(self, osc: AbletonOSCClient) -> None:
        self._osc = osc

    # --- Master volume ---

    async def get_master_volume(self) -> float:
        """Get master track volume (0.0–1.0)."""
        resp = await self._osc.query("/live/master/get/volume")
        return float(resp[0]) if resp else 0.0

    async def set_master_volume(self, value: float) -> None:
        """Set master track volume (0.0–1.0)."""
        value = max(0.0, min(1.0, value))
        self._osc.send("/live/master/set/volume", value)
        logger.debug("Set master volume to %.3f", value)

    # --- Mixer state snapshot ---

    async def get_mixer_state(self) -> dict[str, Any]:
        """Get full mixer state: all tracks with volume, pan, mute, solo.

        Returns:
            Dict with 'master_volume' and 'tracks' list.
        """
        master_vol = await self.get_master_volume()

        num_resp = await self._osc.query("/live/song/get/num_tracks")
        num_tracks = int(num_resp[0]) if num_resp else 0

        tracks: list[dict[str, Any]] = []
        for i in range(num_tracks):
            name_resp = await self._osc.query("/live/track/get/name", i)
            vol_resp = await self._osc.query("/live/track/get/volume", i)
            pan_resp = await self._osc.query("/live/track/get/panning", i)
            mute_resp = await self._osc.query("/live/track/get/mute", i)
            solo_resp = await self._osc.query("/live/track/get/solo", i)

            tracks.append({
                "id": i,
                "name": str(name_resp[0]) if name_resp else f"Track {i}",
                "volume": float(vol_resp[0]) if vol_resp else 0.0,
                "pan": float(pan_resp[0]) if pan_resp else 0.0,
                "mute": bool(int(mute_resp[0])) if mute_resp else False,
                "solo": bool(int(solo_resp[0])) if solo_resp else False,
            })

        return {"master_volume": master_vol, "tracks": tracks}

    # --- Scene management ---

    async def list_scenes(self) -> list[dict[str, Any]]:
        """List all scenes.

        Returns:
            List of dicts: {id, name}.
        """
        num_resp = await self._osc.query("/live/song/get/num_scenes")
        num_scenes = int(num_resp[0]) if num_resp else 0

        scenes: list[dict[str, Any]] = []
        for i in range(num_scenes):
            name_resp = await self._osc.query("/live/scene/get/name", i)
            scenes.append({
                "id": i,
                "name": str(name_resp[0]) if name_resp else f"Scene {i}",
            })

        return scenes

    async def fire_scene(self, scene_id: int) -> None:
        """Fire (launch) a scene."""
        self._osc.send("/live/scene/fire", scene_id)
        logger.info("Fired scene %d", scene_id)

    async def create_scene(self, index: int = -1) -> None:
        """Create a new scene.

        Args:
            index: Position to insert (-1 = end).
        """
        self._osc.send("/live/song/create_scene", index)
        logger.info("Created scene at index %d", index)

    # --- Project info ---

    async def get_project_info(self) -> dict[str, Any]:
        """Get project overview.

        Returns:
            Dict with tempo, time_signature, num_tracks, num_scenes, track_names.
        """
        tempo_resp = await self._osc.query("/live/song/get/tempo")
        sig_num_resp = await self._osc.query("/live/song/get/signature_numerator")
        sig_den_resp = await self._osc.query("/live/song/get/signature_denominator")
        num_tracks_resp = await self._osc.query("/live/song/get/num_tracks")
        num_scenes_resp = await self._osc.query("/live/song/get/num_scenes")

        num_tracks = int(num_tracks_resp[0]) if num_tracks_resp else 0
        track_names: list[str] = []
        for i in range(num_tracks):
            name_resp = await self._osc.query("/live/track/get/name", i)
            track_names.append(str(name_resp[0]) if name_resp else f"Track {i}")

        return {
            "tempo": float(tempo_resp[0]) if tempo_resp else 120.0,
            "time_signature": (
                f"{int(sig_num_resp[0]) if sig_num_resp else 4}"
                f"/{int(sig_den_resp[0]) if sig_den_resp else 4}"
            ),
            "num_tracks": num_tracks,
            "num_scenes": int(num_scenes_resp[0]) if num_scenes_resp else 0,
            "track_names": track_names,
        }
