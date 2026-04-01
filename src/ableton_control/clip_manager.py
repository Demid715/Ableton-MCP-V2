"""MIDI clip creation, note management, and clip automation."""

from typing import Any

from typing_extensions import TypedDict

from src.ableton_control.osc_client import AbletonOSCClient
from src.shared.logger import get_logger

logger = get_logger(__name__)


class MidiNote(TypedDict):
    """MIDI note data."""

    pitch: int       # 0-127
    time: float      # Start time in beats
    duration: float  # Duration in beats
    velocity: int    # 0-127


class AutomationPoint(TypedDict):
    """Automation point data."""

    time: float   # Position in beats
    value: float  # Parameter value (in param's native range)


# Automation param_type constants
PARAM_VOLUME = 0
PARAM_PAN = 1
PARAM_SEND = 2
PARAM_DEVICE = 3


class ClipManager:
    """Manage MIDI clips and notes via OSC."""

    def __init__(self, osc: AbletonOSCClient) -> None:
        self._osc = osc

    async def list_clips(self, track_id: int) -> list[dict[str, Any]]:
        """List clips on a track (Session View slots).

        Args:
            track_id: Track index.

        Returns:
            List of dicts with clip info.
        """
        # AbletonOSC: get clip slots with has_clip status
        num_scenes = await self._osc.query("/live/song/get/num_scenes")
        n_scenes = int(num_scenes[0]) if num_scenes else 0

        clips = []
        for scene_id in range(n_scenes):
            has_clip = await self._osc.query("/live/clip_slot/get/has_clip", track_id, scene_id)
            if has_clip and int(has_clip[0]):
                name = await self._osc.query("/live/clip/get/name", track_id, scene_id)
                clips.append({
                    "track_id": track_id,
                    "scene_id": scene_id,
                    "name": str(name[0]) if name else f"Clip {scene_id}",
                })

        return clips

    async def create_midi_clip(self, track_id: int, scene_id: int, length_beats: float = 16.0) -> dict[str, Any]:
        """Create an empty MIDI clip.

        Args:
            track_id: Track index.
            scene_id: Scene (slot) index.
            length_beats: Clip length in beats (16.0 = 4 bars at 4/4).

        Returns:
            Dict with clip info.
        """
        self._osc.send("/live/clip_slot/create_clip", track_id, scene_id, length_beats)
        logger.info("Created MIDI clip: track=%d scene=%d length=%.1f beats", track_id, scene_id, length_beats)
        return {"track_id": track_id, "scene_id": scene_id, "length_beats": length_beats}

    async def add_notes_to_clip(self, track_id: int, scene_id: int, notes: list[MidiNote]) -> int:
        """Add MIDI notes to a clip.

        Args:
            track_id: Track index.
            scene_id: Scene index (clip slot).
            notes: List of MidiNote dicts.

        Returns:
            Number of notes added.
        """
        for note in notes:
            pitch = max(0, min(127, note["pitch"]))
            time = max(0.0, note["time"])
            duration = max(0.01, note["duration"])
            velocity = max(0, min(127, note["velocity"]))
            self._osc.send(
                "/live/clip/set/notes",
                track_id, scene_id,
                pitch, time, duration, velocity, 0,  # 0 = mute off
            )

        logger.info("Added %d notes to clip track=%d scene=%d", len(notes), track_id, scene_id)
        return len(notes)

    async def get_clip_notes(self, track_id: int, scene_id: int) -> list[MidiNote]:
        """Get all notes from a clip.

        Args:
            track_id: Track index.
            scene_id: Scene index.

        Returns:
            List of MidiNote dicts.
        """
        result = await self._osc.query("/live/clip/get/notes", track_id, scene_id)
        notes: list[MidiNote] = []

        if not result:
            return notes

        # AbletonOSC returns flat list: [pitch, time, duration, velocity, mute, ...]
        i = 0
        while i + 4 <= len(result):
            notes.append({
                "pitch": int(result[i]),
                "time": float(result[i + 1]),
                "duration": float(result[i + 2]),
                "velocity": int(result[i + 3]),
            })
            i += 5  # skip mute flag too

        return notes

    async def remove_notes_from_clip(self, track_id: int, scene_id: int) -> None:
        """Remove all notes from a clip.

        Args:
            track_id: Track index.
            scene_id: Scene index.
        """
        self._osc.send("/live/clip/remove/notes", track_id, scene_id)
        logger.info("Removed all notes from clip track=%d scene=%d", track_id, scene_id)

    async def set_clip_name(self, track_id: int, scene_id: int, name: str) -> None:
        """Set clip name.

        Args:
            track_id: Track index.
            scene_id: Scene index.
            name: New clip name.
        """
        self._osc.send("/live/clip/set/name", track_id, scene_id, name)

    async def duplicate_clip(self, track_id: int, scene_id: int) -> None:
        """Duplicate a clip to the next empty slot.

        Args:
            track_id: Track index.
            scene_id: Source scene index.
        """
        self._osc.send("/live/clip_slot/duplicate_clip_to", track_id, scene_id, track_id, scene_id + 1)
        logger.info("Duplicated clip from scene %d to %d on track %d", scene_id, scene_id + 1, track_id)

    async def quantize_clip(self, track_id: int, scene_id: int, grid: float = 0.25) -> None:
        """Quantize notes in a clip.

        Args:
            track_id: Track index.
            scene_id: Scene index.
            grid: Quantize grid in beats (0.25 = 1/16, 0.5 = 1/8, 1.0 = 1/4).
        """
        self._osc.send("/live/clip/quantize", track_id, scene_id, grid, 1.0)
        logger.info("Quantized clip track=%d scene=%d grid=%.2f", track_id, scene_id, grid)

    # --- Clip Automation ---

    async def automation_create(
        self,
        track_id: int,
        scene_id: int,
        param_type: int,
        p1: int = 0,
        p2: int = 0,
    ) -> dict[str, Any]:
        """Create/access automation envelope on a clip parameter.

        Args:
            track_id: Track index.
            scene_id: Scene index.
            param_type: 0=volume, 1=pan, 2=send (p1=send_index), 3=device (p1=device_id, p2=param_id).
            p1: Extra index (send_index or device_id).
            p2: Extra index (param_id for device params).

        Returns:
            Dict with track_id, scene_id, param_type, success flag.
        """
        result = await self._osc.query(
            "/live/clip/automation/create", track_id, scene_id, param_type, p1, p2,
        )
        success = bool(result and len(result) >= 3 and int(result[2]) == 1)
        logger.info(
            "Automation create: track=%d scene=%d param_type=%d success=%s",
            track_id, scene_id, param_type, success,
        )
        return {
            "track_id": track_id,
            "scene_id": scene_id,
            "param_type": param_type,
            "p1": p1,
            "p2": p2,
            "success": success,
        }

    async def automation_insert(
        self,
        track_id: int,
        scene_id: int,
        param_type: int,
        p1: int,
        p2: int,
        time: float,
        value: float,
    ) -> dict[str, Any]:
        """Insert a point into clip automation envelope.

        Args:
            track_id: Track index.
            scene_id: Scene index.
            param_type: 0=volume, 1=pan, 2=send, 3=device.
            p1: Extra index (send_index or device_id).
            p2: Extra index (param_id for device params).
            time: Position in beats.
            value: Parameter value (in param's native range).

        Returns:
            Dict with inserted point info.
        """
        result = await self._osc.query(
            "/live/clip/automation/insert",
            track_id, scene_id, param_type, p1, p2, time, value,
        )
        success = bool(result and len(result) >= 4 and int(result[0]) >= 0)
        logger.info(
            "Automation insert: track=%d scene=%d time=%.3f value=%.3f success=%s",
            track_id, scene_id, time, value, success,
        )
        return {
            "track_id": track_id,
            "scene_id": scene_id,
            "time": time,
            "value": value,
            "success": success,
        }

    async def automation_get(
        self,
        track_id: int,
        scene_id: int,
        param_type: int,
        p1: int = 0,
        p2: int = 0,
    ) -> list[AutomationPoint]:
        """Get automation points from a clip envelope.

        Args:
            track_id: Track index.
            scene_id: Scene index.
            param_type: 0=volume, 1=pan, 2=send, 3=device.
            p1: Extra index (send_index or device_id).
            p2: Extra index (param_id for device params).

        Returns:
            List of AutomationPoint dicts.
        """
        result = await self._osc.query(
            "/live/clip/automation/get", track_id, scene_id, param_type, p1, p2,
        )
        points: list[AutomationPoint] = []

        if not result or len(result) < 1:
            return points

        count = int(result[0])
        # Parse flat list: (count, time1, val1, time2, val2, ...)
        idx = 1
        for _ in range(count):
            if idx + 1 < len(result):
                points.append({
                    "time": float(result[idx]),
                    "value": float(result[idx + 1]),
                })
                idx += 2

        return points

    async def automation_clear(
        self,
        track_id: int,
        scene_id: int,
        param_type: int,
        p1: int = 0,
        p2: int = 0,
    ) -> dict[str, Any]:
        """Clear automation envelope on a clip parameter.

        Args:
            track_id: Track index.
            scene_id: Scene index.
            param_type: 0=volume, 1=pan, 2=send, 3=device.
            p1: Extra index (send_index or device_id).
            p2: Extra index (param_id for device params).

        Returns:
            Dict with success flag.
        """
        result = await self._osc.query(
            "/live/clip/automation/clear", track_id, scene_id, param_type, p1, p2,
        )
        success = bool(result and len(result) >= 3 and int(result[2]) == 1)
        logger.info(
            "Automation clear: track=%d scene=%d param_type=%d success=%s",
            track_id, scene_id, param_type, success,
        )
        return {
            "track_id": track_id,
            "scene_id": scene_id,
            "param_type": param_type,
            "success": success,
        }
