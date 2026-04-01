"""Tests for track manager."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from src.ableton_control.osc_client import AbletonOSCClient
from src.ableton_control.track_manager import TrackManager


@pytest.fixture
def mock_osc():
    osc = MagicMock(spec=AbletonOSCClient)
    osc.send = MagicMock()
    osc.query = AsyncMock()
    return osc


@pytest.fixture
def tracks(mock_osc):
    return TrackManager(mock_osc)


@pytest.mark.asyncio
async def test_list_tracks(tracks, mock_osc):
    mock_osc.query.side_effect = [
        [3],            # num_tracks
        ["Vocals"],     # track 0 name
        ["Drums"],      # track 1 name
        ["Bass"],       # track 2 name
    ]
    result = await tracks.list_tracks()
    assert len(result) == 3
    assert result[0] == {"id": 0, "name": "Vocals"}
    assert result[1] == {"id": 1, "name": "Drums"}
    assert result[2] == {"id": 2, "name": "Bass"}


@pytest.mark.asyncio
async def test_create_midi_track(tracks, mock_osc):
    mock_osc.query.return_value = [5]
    idx = await tracks.create_midi_track()
    mock_osc.send.assert_called_with("/live/song/create_midi_track", -1)
    assert idx == 4


@pytest.mark.asyncio
async def test_create_midi_track_with_name(tracks, mock_osc):
    mock_osc.query.return_value = [6]
    idx = await tracks.create_midi_track(name="Lead Synth")
    assert idx == 5
    mock_osc.send.assert_any_call("/live/track/set/name", 5, "Lead Synth")


@pytest.mark.asyncio
async def test_create_audio_track(tracks, mock_osc):
    mock_osc.query.return_value = [4]
    idx = await tracks.create_audio_track()
    mock_osc.send.assert_called_with("/live/song/create_audio_track", -1)
    assert idx == 3


@pytest.mark.asyncio
async def test_delete_track(tracks, mock_osc):
    await tracks.delete_track(2)
    mock_osc.send.assert_called_with("/live/song/delete_track", 2)


@pytest.mark.asyncio
async def test_rename_track(tracks, mock_osc):
    await tracks.rename_track(0, "My Vocals")
    mock_osc.send.assert_called_with("/live/track/set/name", 0, "My Vocals")


@pytest.mark.asyncio
async def test_set_track_volume(tracks, mock_osc):
    await tracks.set_track_volume(1, 0.75)
    mock_osc.send.assert_called_with("/live/track/set/volume", 1, 0.75)


@pytest.mark.asyncio
async def test_set_track_volume_clamp(tracks, mock_osc):
    await tracks.set_track_volume(0, 1.5)
    mock_osc.send.assert_called_with("/live/track/set/volume", 0, 1.0)
    await tracks.set_track_volume(0, -0.5)
    mock_osc.send.assert_called_with("/live/track/set/volume", 0, 0.0)


@pytest.mark.asyncio
async def test_set_track_pan(tracks, mock_osc):
    await tracks.set_track_pan(0, -0.3)
    mock_osc.send.assert_called_with("/live/track/set/panning", 0, -0.3)


@pytest.mark.asyncio
async def test_mute_track(tracks, mock_osc):
    await tracks.mute_track(1, True)
    mock_osc.send.assert_called_with("/live/track/set/mute", 1, 1)
    await tracks.mute_track(1, False)
    mock_osc.send.assert_called_with("/live/track/set/mute", 1, 0)


@pytest.mark.asyncio
async def test_solo_track(tracks, mock_osc):
    await tracks.solo_track(2)
    mock_osc.send.assert_called_with("/live/track/set/solo", 2, 1)


@pytest.mark.asyncio
async def test_arm_track(tracks, mock_osc):
    await tracks.arm_track(0)
    mock_osc.send.assert_called_with("/live/track/set/arm", 0, 1)


@pytest.mark.asyncio
async def test_set_track_send(tracks, mock_osc):
    await tracks.set_track_send(1, 0, 0.6)
    mock_osc.send.assert_called_with("/live/track/set/send", 1, 0, 0.6)


@pytest.mark.asyncio
async def test_set_track_send_clamp(tracks, mock_osc):
    await tracks.set_track_send(0, 0, 2.0)
    mock_osc.send.assert_called_with("/live/track/set/send", 0, 0, 1.0)
