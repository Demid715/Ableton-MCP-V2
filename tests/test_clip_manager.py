"""Tests for clip manager."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from src.ableton_control.clip_manager import (
    PARAM_DEVICE,
    PARAM_PAN,
    PARAM_SEND,
    PARAM_VOLUME,
    ClipManager,
)
from src.ableton_control.osc_client import AbletonOSCClient


@pytest.fixture
def mock_osc():
    osc = MagicMock(spec=AbletonOSCClient)
    osc.send = MagicMock()
    osc.query = AsyncMock()
    return osc


@pytest.fixture
def clips(mock_osc):
    return ClipManager(mock_osc)


# --- list_clips ---


@pytest.mark.asyncio
async def test_list_clips(clips, mock_osc):
    mock_osc.query.side_effect = [
        [3],            # num_scenes
        [1],            # scene 0 has clip
        ["Intro"],      # clip 0 name
        [0],            # scene 1 no clip
        [1],            # scene 2 has clip
        ["Chorus"],     # clip 2 name
    ]
    result = await clips.list_clips(0)
    assert len(result) == 2
    assert result[0] == {"track_id": 0, "scene_id": 0, "name": "Intro"}
    assert result[1] == {"track_id": 0, "scene_id": 2, "name": "Chorus"}


@pytest.mark.asyncio
async def test_list_clips_empty(clips, mock_osc):
    mock_osc.query.side_effect = [[0]]  # 0 scenes
    result = await clips.list_clips(0)
    assert result == []


@pytest.mark.asyncio
async def test_list_clips_no_clips_in_slots(clips, mock_osc):
    mock_osc.query.side_effect = [
        [2],  # 2 scenes
        [0],  # scene 0 no clip
        [0],  # scene 1 no clip
    ]
    result = await clips.list_clips(0)
    assert result == []


@pytest.mark.asyncio
async def test_list_clips_fallback_name(clips, mock_osc):
    mock_osc.query.side_effect = [
        [1],   # 1 scene
        [1],   # has clip
        [],    # empty name
    ]
    result = await clips.list_clips(0)
    assert result[0]["name"] == "Clip 0"


# --- create_midi_clip ---


@pytest.mark.asyncio
async def test_create_midi_clip_default_length(clips, mock_osc):
    result = await clips.create_midi_clip(0, 0)
    mock_osc.send.assert_called_with("/live/clip_slot/create_clip", 0, 0, 16.0)
    assert result == {"track_id": 0, "scene_id": 0, "length_beats": 16.0}


@pytest.mark.asyncio
async def test_create_midi_clip_custom_length(clips, mock_osc):
    result = await clips.create_midi_clip(1, 2, length_beats=8.0)
    mock_osc.send.assert_called_with("/live/clip_slot/create_clip", 1, 2, 8.0)
    assert result["length_beats"] == 8.0


# --- add_notes_to_clip ---


@pytest.mark.asyncio
async def test_add_notes_to_clip(clips, mock_osc):
    notes = [
        {"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 100},
        {"pitch": 64, "time": 1.0, "duration": 0.5, "velocity": 80},
    ]
    count = await clips.add_notes_to_clip(0, 0, notes)
    assert count == 2
    mock_osc.send.assert_any_call("/live/clip/set/notes", 0, 0, 60, 0.0, 1.0, 100, 0)
    mock_osc.send.assert_any_call("/live/clip/set/notes", 0, 0, 64, 1.0, 0.5, 80, 0)


@pytest.mark.asyncio
async def test_add_notes_clamp_pitch(clips, mock_osc):
    notes = [{"pitch": 200, "time": 0.0, "duration": 1.0, "velocity": 100}]
    await clips.add_notes_to_clip(0, 0, notes)
    mock_osc.send.assert_called_with("/live/clip/set/notes", 0, 0, 127, 0.0, 1.0, 100, 0)


@pytest.mark.asyncio
async def test_add_notes_clamp_velocity(clips, mock_osc):
    notes = [{"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": -5}]
    await clips.add_notes_to_clip(0, 0, notes)
    mock_osc.send.assert_called_with("/live/clip/set/notes", 0, 0, 60, 0.0, 1.0, 0, 0)


@pytest.mark.asyncio
async def test_add_notes_clamp_duration(clips, mock_osc):
    notes = [{"pitch": 60, "time": 0.0, "duration": -1.0, "velocity": 100}]
    await clips.add_notes_to_clip(0, 0, notes)
    mock_osc.send.assert_called_with("/live/clip/set/notes", 0, 0, 60, 0.0, 0.01, 100, 0)


@pytest.mark.asyncio
async def test_add_notes_empty_list(clips, mock_osc):
    count = await clips.add_notes_to_clip(0, 0, [])
    assert count == 0
    mock_osc.send.assert_not_called()


# --- get_clip_notes ---


@pytest.mark.asyncio
async def test_get_clip_notes(clips, mock_osc):
    # AbletonOSC returns flat: [pitch, time, dur, vel, mute, ...]
    mock_osc.query.return_value = [60, 0.0, 1.0, 100, 0, 64, 1.0, 0.5, 80, 0]
    notes = await clips.get_clip_notes(0, 0)
    assert len(notes) == 2
    assert notes[0] == {"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 100}
    assert notes[1] == {"pitch": 64, "time": 1.0, "duration": 0.5, "velocity": 80}


@pytest.mark.asyncio
async def test_get_clip_notes_empty(clips, mock_osc):
    mock_osc.query.return_value = []
    notes = await clips.get_clip_notes(0, 0)
    assert notes == []


@pytest.mark.asyncio
async def test_get_clip_notes_none_response(clips, mock_osc):
    mock_osc.query.return_value = None
    notes = await clips.get_clip_notes(0, 0)
    assert notes == []


@pytest.mark.asyncio
async def test_get_clip_notes_partial_data(clips, mock_osc):
    # Only 3 values — not enough for a full note (needs 5)
    mock_osc.query.return_value = [60, 0.0, 1.0]
    notes = await clips.get_clip_notes(0, 0)
    assert notes == []


# --- remove_notes_from_clip ---


@pytest.mark.asyncio
async def test_remove_notes_from_clip(clips, mock_osc):
    await clips.remove_notes_from_clip(0, 0)
    mock_osc.send.assert_called_with("/live/clip/remove/notes", 0, 0)


# --- set_clip_name ---


@pytest.mark.asyncio
async def test_set_clip_name(clips, mock_osc):
    await clips.set_clip_name(0, 0, "My Clip")
    mock_osc.send.assert_called_with("/live/clip/set/name", 0, 0, "My Clip")


# --- duplicate_clip ---


@pytest.mark.asyncio
async def test_duplicate_clip(clips, mock_osc):
    await clips.duplicate_clip(0, 1)
    mock_osc.send.assert_called_with("/live/clip_slot/duplicate_clip_to", 0, 1, 0, 2)


# --- quantize_clip ---


@pytest.mark.asyncio
async def test_quantize_clip_default_grid(clips, mock_osc):
    await clips.quantize_clip(0, 0)
    mock_osc.send.assert_called_with("/live/clip/quantize", 0, 0, 0.25, 1.0)


@pytest.mark.asyncio
async def test_quantize_clip_custom_grid(clips, mock_osc):
    await clips.quantize_clip(1, 0, grid=0.5)
    mock_osc.send.assert_called_with("/live/clip/quantize", 1, 0, 0.5, 1.0)


# ===========================================================================
# Task 5: Clip Automation
# ===========================================================================


# --- automation_create ---


@pytest.mark.asyncio
async def test_automation_create_volume(clips, mock_osc):
    """Create volume automation envelope."""
    mock_osc.query.return_value = [0, 0, 1]  # track, scene, success
    result = await clips.automation_create(0, 0, PARAM_VOLUME)
    mock_osc.query.assert_called_with(
        "/live/clip/automation/create", 0, 0, PARAM_VOLUME, 0, 0,
    )
    assert result["success"] is True
    assert result["param_type"] == PARAM_VOLUME


@pytest.mark.asyncio
async def test_automation_create_pan(clips, mock_osc):
    """Create pan automation envelope."""
    mock_osc.query.return_value = [0, 0, 1]
    result = await clips.automation_create(0, 0, PARAM_PAN)
    assert result["success"] is True
    assert result["param_type"] == PARAM_PAN


@pytest.mark.asyncio
async def test_automation_create_send(clips, mock_osc):
    """Create send automation envelope with send_index."""
    mock_osc.query.return_value = [0, 0, 1]
    result = await clips.automation_create(0, 0, PARAM_SEND, p1=1)
    mock_osc.query.assert_called_with(
        "/live/clip/automation/create", 0, 0, PARAM_SEND, 1, 0,
    )
    assert result["success"] is True
    assert result["p1"] == 1


@pytest.mark.asyncio
async def test_automation_create_device_param(clips, mock_osc):
    """Create device parameter automation (e.g. EQ Eight freq)."""
    mock_osc.query.return_value = [0, 0, 1]
    result = await clips.automation_create(0, 0, PARAM_DEVICE, p1=0, p2=3)
    mock_osc.query.assert_called_with(
        "/live/clip/automation/create", 0, 0, PARAM_DEVICE, 0, 3,
    )
    assert result["success"] is True
    assert result["p1"] == 0
    assert result["p2"] == 3


@pytest.mark.asyncio
async def test_automation_create_failure(clips, mock_osc):
    """Graceful failure when clip doesn't exist."""
    mock_osc.query.return_value = [-1, -1, 0]  # error response
    result = await clips.automation_create(99, 99, PARAM_VOLUME)
    assert result["success"] is False


# --- automation_insert ---


@pytest.mark.asyncio
async def test_automation_insert_points(clips, mock_osc):
    """Insert automation point with correct OSC args."""
    mock_osc.query.return_value = [0, 0, 2.0, 0.75]
    result = await clips.automation_insert(0, 0, PARAM_VOLUME, 0, 0, 2.0, 0.75)
    mock_osc.query.assert_called_with(
        "/live/clip/automation/insert", 0, 0, PARAM_VOLUME, 0, 0, 2.0, 0.75,
    )
    assert result["time"] == 2.0
    assert result["value"] == 0.75
    assert result["success"] is True


@pytest.mark.asyncio
async def test_automation_insert_device_param(clips, mock_osc):
    """Insert point on device parameter automation."""
    mock_osc.query.return_value = [0, 0, 4.0, 0.5]
    result = await clips.automation_insert(0, 0, PARAM_DEVICE, 0, 3, 4.0, 0.5)
    mock_osc.query.assert_called_with(
        "/live/clip/automation/insert", 0, 0, PARAM_DEVICE, 0, 3, 4.0, 0.5,
    )
    assert result["success"] is True


@pytest.mark.asyncio
async def test_automation_insert_failure(clips, mock_osc):
    """Graceful failure on insert."""
    mock_osc.query.return_value = [-1, -1, 0.0, 0.0]
    result = await clips.automation_insert(99, 99, PARAM_VOLUME, 0, 0, 0.0, 0.5)
    assert result["success"] is False


# --- automation_get ---


@pytest.mark.asyncio
async def test_automation_get_returns_points(clips, mock_osc):
    """Get returns N points after N inserts."""
    # Simulates 5 points: (count=5, time1, val1, ..., time5, val5)
    mock_osc.query.return_value = [
        5,
        0.0, 0.0,
        2.0, 0.25,
        4.0, 0.5,
        6.0, 0.75,
        8.0, 1.0,
    ]
    points = await clips.automation_get(0, 0, PARAM_VOLUME)
    assert len(points) == 5
    assert points[0] == {"time": 0.0, "value": 0.0}
    assert points[4] == {"time": 8.0, "value": 1.0}


@pytest.mark.asyncio
async def test_automation_get_empty(clips, mock_osc):
    """Get returns empty list when no points."""
    mock_osc.query.return_value = [0]
    points = await clips.automation_get(0, 0, PARAM_VOLUME)
    assert points == []


@pytest.mark.asyncio
async def test_automation_get_none_response(clips, mock_osc):
    """Get handles None response gracefully."""
    mock_osc.query.return_value = None
    points = await clips.automation_get(0, 0, PARAM_VOLUME)
    assert points == []


@pytest.mark.asyncio
async def test_automation_get_device_param(clips, mock_osc):
    """Get points from device parameter envelope."""
    mock_osc.query.return_value = [2, 0.0, 0.3, 4.0, 0.8]
    points = await clips.automation_get(0, 0, PARAM_DEVICE, p1=0, p2=3)
    mock_osc.query.assert_called_with(
        "/live/clip/automation/get", 0, 0, PARAM_DEVICE, 0, 3,
    )
    assert len(points) == 2
    assert points[0] == {"time": 0.0, "value": 0.3}
    assert points[1] == {"time": 4.0, "value": 0.8}


# --- automation_clear ---


@pytest.mark.asyncio
async def test_automation_clear(clips, mock_osc):
    """Clear automation envelope."""
    mock_osc.query.return_value = [0, 0, 1]
    result = await clips.automation_clear(0, 0, PARAM_VOLUME)
    mock_osc.query.assert_called_with(
        "/live/clip/automation/clear", 0, 0, PARAM_VOLUME, 0, 0,
    )
    assert result["success"] is True


@pytest.mark.asyncio
async def test_automation_clear_device_param(clips, mock_osc):
    """Clear device parameter automation."""
    mock_osc.query.return_value = [0, 0, 1]
    result = await clips.automation_clear(0, 0, PARAM_DEVICE, p1=0, p2=3)
    assert result["success"] is True


@pytest.mark.asyncio
async def test_automation_clear_failure(clips, mock_osc):
    """Graceful failure on clear."""
    mock_osc.query.return_value = [-1, -1, 0]
    result = await clips.automation_clear(99, 99, PARAM_VOLUME)
    assert result["success"] is False
