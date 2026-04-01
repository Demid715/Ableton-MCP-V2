""".als Editor MCP Server — FastMCP tools for offline XML editing of Ableton projects.

All tools operate on .als files (gzip-compressed XML).
Workflow: save in Ableton → edit XML → reload in Ableton.
"""

from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

from src.shared.logger import get_logger

logger = get_logger(__name__)

mcp = FastMCP("ALS Editor")


def _safe(fn: Any, *args: Any, **kwargs: Any) -> Any:
    """Wrap .als operations with error handling — server never crashes."""
    try:
        return fn(*args, **kwargs)
    except Exception as e:
        logger.error("ALS tool error: %s", e)
        return {"error": str(e)}


# ===========================================================================
# Structure
# ===========================================================================


@mcp.tool()
def als_get_structure(file_path: str) -> Any:
    """Read .als project structure: tracks, clips, devices, tempo.

    Args:
        file_path: Path to .als file.
    """
    from src.als_editor.parser import als_read
    from src.als_editor.structure import als_get_structure as _get_structure

    def _do() -> Any:
        tree = als_read(Path(file_path))
        return _get_structure(tree)

    return _safe(_do)


# ===========================================================================
# MIDI Clips
# ===========================================================================


@mcp.tool()
def als_add_midi_clip(
    file_path: str,
    track_index: int,
    position: float,
    length: float,
    notes: list[dict[str, Any]],
    name: str = "",
) -> Any:
    """Add a MIDI clip to arrangement view.

    Args:
        file_path: Path to .als file.
        track_index: Track index (0-based, MIDI tracks only).
        position: Start position in beats.
        length: Clip length in beats.
        notes: List of {pitch, time, duration, velocity}.
        name: Clip name.
    """
    from src.als_editor.midi_clip import als_add_midi_clip as _add_clip
    from src.als_editor.parser import als_read
    from src.als_editor.workflow import save_and_backup

    def _do() -> Any:
        p = Path(file_path)
        tree = als_read(p)
        _add_clip(tree, track_index, position, length, notes, name=name)
        save_and_backup(p, tree)
        return {"status": "ok", "track": track_index, "position": position}

    return _safe(_do)


@mcp.tool()
def als_edit_clip(
    file_path: str,
    track_index: int,
    clip_id: str,
    notes: list[dict[str, Any]],
) -> Any:
    """Replace notes in an arrangement MIDI clip.

    Args:
        file_path: Path to .als file.
        track_index: Track index.
        clip_id: Clip Id attribute.
        notes: New notes: [{pitch, time, duration, velocity}].
    """
    from src.als_editor.clip_ops import als_edit_clip as _edit
    from src.als_editor.parser import als_read
    from src.als_editor.workflow import save_and_backup

    def _do() -> Any:
        p = Path(file_path)
        tree = als_read(p)
        _edit(tree, track_index, clip_id, notes)
        save_and_backup(p, tree)
        return {"status": "ok", "clip_id": clip_id}

    return _safe(_do)


@mcp.tool()
def als_delete_clip(
    file_path: str,
    track_index: int,
    clip_id: str,
) -> Any:
    """Delete an arrangement clip.

    Args:
        file_path: Path to .als file.
        track_index: Track index.
        clip_id: Clip Id attribute.
    """
    from src.als_editor.clip_ops import als_delete_clip as _delete
    from src.als_editor.parser import als_read
    from src.als_editor.workflow import save_and_backup

    def _do() -> Any:
        p = Path(file_path)
        tree = als_read(p)
        _delete(tree, track_index, clip_id)
        save_and_backup(p, tree)
        return {"status": "ok", "deleted": clip_id}

    return _safe(_do)


@mcp.tool()
def als_move_clip(
    file_path: str,
    track_index: int,
    clip_id: str,
    new_position: float,
) -> Any:
    """Move an arrangement clip to a new position.

    Args:
        file_path: Path to .als file.
        track_index: Track index.
        clip_id: Clip Id attribute.
        new_position: New position in beats.
    """
    from src.als_editor.clip_ops import als_move_clip as _move
    from src.als_editor.parser import als_read
    from src.als_editor.workflow import save_and_backup

    def _do() -> Any:
        p = Path(file_path)
        tree = als_read(p)
        _move(tree, track_index, clip_id, new_position)
        save_and_backup(p, tree)
        return {"status": "ok", "clip_id": clip_id, "position": new_position}

    return _safe(_do)


@mcp.tool()
def als_duplicate_clip(
    file_path: str,
    track_index: int,
    clip_id: str,
    new_position: float,
) -> Any:
    """Duplicate an arrangement clip to a new position.

    Args:
        file_path: Path to .als file.
        track_index: Track index.
        clip_id: Clip Id attribute.
        new_position: Position for the duplicate in beats.
    """
    from src.als_editor.clip_ops import als_duplicate_clip as _dup
    from src.als_editor.parser import als_read
    from src.als_editor.workflow import save_and_backup

    def _do() -> Any:
        p = Path(file_path)
        tree = als_read(p)
        _dup(tree, track_index, clip_id, new_position)
        save_and_backup(p, tree)
        return {"status": "ok", "clip_id": clip_id, "new_position": new_position}

    return _safe(_do)


# ===========================================================================
# Automation
# ===========================================================================


@mcp.tool()
def als_add_automation(
    file_path: str,
    track_index: int,
    param_name: str,
    points: list[list[float]],
) -> Any:
    """Create automation envelope on a track parameter.

    Args:
        file_path: Path to .als file.
        track_index: Track index (0-based, Midi+Audio+Return).
        param_name: Parameter name (e.g. "Volume", "Pan").
        points: List of [time, value] pairs. Value 0.0-1.0 normalized.
    """
    from src.als_editor.automation import als_add_automation as _add
    from src.als_editor.parser import als_read
    from src.als_editor.workflow import save_and_backup

    def _do() -> Any:
        p = Path(file_path)
        tree = als_read(p)
        tuples = [(pt[0], pt[1]) for pt in points]
        _add(tree, track_index, param_name, tuples)
        save_and_backup(p, tree)
        return {"status": "ok", "param": param_name, "points": len(points)}

    return _safe(_do)


@mcp.tool()
def als_edit_automation(
    file_path: str,
    track_index: int,
    param_name: str,
    points: list[list[float]],
) -> Any:
    """Replace automation points for an existing envelope.

    Args:
        file_path: Path to .als file.
        track_index: Track index.
        param_name: Parameter name.
        points: New [time, value] pairs.
    """
    from src.als_editor.automation import als_edit_automation as _edit
    from src.als_editor.parser import als_read
    from src.als_editor.workflow import save_and_backup

    def _do() -> Any:
        p = Path(file_path)
        tree = als_read(p)
        tuples = [(pt[0], pt[1]) for pt in points]
        _edit(tree, track_index, param_name, tuples)
        save_and_backup(p, tree)
        return {"status": "ok", "param": param_name, "points": len(points)}

    return _safe(_do)


@mcp.tool()
def als_delete_automation(
    file_path: str,
    track_index: int,
    param_name: str,
) -> Any:
    """Delete an automation envelope from a track.

    Args:
        file_path: Path to .als file.
        track_index: Track index.
        param_name: Parameter name.
    """
    from src.als_editor.automation import als_delete_automation as _delete
    from src.als_editor.parser import als_read
    from src.als_editor.workflow import save_and_backup

    def _do() -> Any:
        p = Path(file_path)
        tree = als_read(p)
        _delete(tree, track_index, param_name)
        save_and_backup(p, tree)
        return {"status": "ok", "deleted": param_name}

    return _safe(_do)


# ===========================================================================
# Song Structure
# ===========================================================================


@mcp.tool()
def als_set_markers(
    file_path: str,
    markers: list[dict[str, Any]],
) -> Any:
    """Set arrangement markers (Intro, Verse, Chorus, etc.).

    Args:
        file_path: Path to .als file.
        markers: List of {"name": str, "time": float}.
    """
    from src.als_editor.parser import als_read
    from src.als_editor.song_structure import als_set_markers as _set
    from src.als_editor.workflow import save_and_backup

    def _do() -> Any:
        p = Path(file_path)
        tree = als_read(p)
        _set(tree, markers)
        save_and_backup(p, tree)
        return {"status": "ok", "markers": len(markers)}

    return _safe(_do)


@mcp.tool()
def als_set_loop(
    file_path: str,
    start: float,
    length: float,
    enabled: bool = True,
) -> Any:
    """Set arrangement loop region.

    Args:
        file_path: Path to .als file.
        start: Loop start in beats.
        length: Loop length in beats.
        enabled: Loop on/off.
    """
    from src.als_editor.parser import als_read
    from src.als_editor.song_structure import als_set_loop as _set
    from src.als_editor.workflow import save_and_backup

    def _do() -> Any:
        p = Path(file_path)
        tree = als_read(p)
        _set(tree, start, length, enabled)
        save_and_backup(p, tree)
        return {"status": "ok", "start": start, "length": length}

    return _safe(_do)


@mcp.tool()
def als_add_device(
    file_path: str,
    track_index: int,
    device_name: str,
    device_type: str = "AudioEffectDevice",
) -> Any:
    """Add a device to a track's DeviceChain in XML.

    Args:
        file_path: Path to .als file.
        track_index: Track index.
        device_name: Display name of the device.
        device_type: XML tag (AudioEffectDevice, MidiEffectDevice, etc.).
    """
    from src.als_editor.parser import als_read
    from src.als_editor.song_structure import als_add_device as _add
    from src.als_editor.workflow import save_and_backup

    def _do() -> Any:
        p = Path(file_path)
        tree = als_read(p)
        _add(tree, track_index, device_name, device_type)
        save_and_backup(p, tree)
        return {"status": "ok", "device": device_name, "track": track_index}

    return _safe(_do)


# ===========================================================================
# Workflow
# ===========================================================================


@mcp.tool()
def als_save_project(file_path: str) -> Any:
    """Save and backup the .als project (no modifications, just backup).

    Args:
        file_path: Path to .als file.
    """
    from src.als_editor.parser import als_read
    from src.als_editor.workflow import save_and_backup

    def _do() -> Any:
        p = Path(file_path)
        tree = als_read(p)
        save_and_backup(p, tree)
        return {"status": "ok", "path": str(p)}

    return _safe(_do)


@mcp.tool()
def als_undo(file_path: str) -> Any:
    """Undo the last .als edit (restore from backup).

    Args:
        file_path: Path to .als file.
    """
    from src.als_editor.workflow import als_undo as _undo

    def _do() -> Any:
        p = Path(file_path)
        _undo(p)
        return {"status": "ok", "restored": str(p)}

    return _safe(_do)
