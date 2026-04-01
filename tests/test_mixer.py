"""Tests for mixer controls."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from src.ableton_control.mixer import Mixer
from src.ableton_control.osc_client import AbletonOSCClient


@pytest.fixture
def mock_osc():
    osc = MagicMock(spec=AbletonOSCClient)
    osc.send = MagicMock()
    osc.query = AsyncMock()
    return osc


@pytest.fixture
def mixer(mock_osc):
    return Mixer(mock_osc)


# --- Master volume ---


@pytest.mark.asyncio
async def test_get_master_volume(mixer, mock_osc):
    mock_osc.query.return_value = [0.85]
    result = await mixer.get_master_volume()
    assert result == 0.85
    mock_osc.query.assert_called_with("/live/master/get/volume")


@pytest.mark.asyncio
async def test_get_master_volume_empty_response(mixer, mock_osc):
    mock_osc.query.return_value = []
    result = await mixer.get_master_volume()
    assert result == 0.0


@pytest.mark.asyncio
async def test_set_master_volume(mixer, mock_osc):
    await mixer.set_master_volume(0.75)
    mock_osc.send.assert_called_with("/live/master/set/volume", 0.75)


@pytest.mark.asyncio
async def test_set_master_volume_clamp_high(mixer, mock_osc):
    await mixer.set_master_volume(1.5)
    mock_osc.send.assert_called_with("/live/master/set/volume", 1.0)


@pytest.mark.asyncio
async def test_set_master_volume_clamp_low(mixer, mock_osc):
    await mixer.set_master_volume(-0.5)
    mock_osc.send.assert_called_with("/live/master/set/volume", 0.0)


# --- Mixer state ---


@pytest.mark.asyncio
async def test_get_mixer_state(mixer, mock_osc):
    mock_osc.query.side_effect = [
        [0.9],       # master volume
        [2],         # num_tracks
        ["Vocals"],  # track 0 name
        [0.8],       # track 0 volume
        [0.0],       # track 0 pan
        [0],         # track 0 mute
        [0],         # track 0 solo
        ["Drums"],   # track 1 name
        [0.7],       # track 1 volume
        [-0.3],      # track 1 pan
        [1],         # track 1 mute
        [0],         # track 1 solo
    ]
    result = await mixer.get_mixer_state()
    assert result["master_volume"] == 0.9
    assert len(result["tracks"]) == 2
    assert result["tracks"][0] == {
        "id": 0, "name": "Vocals", "volume": 0.8,
        "pan": 0.0, "mute": False, "solo": False,
    }
    assert result["tracks"][1] == {
        "id": 1, "name": "Drums", "volume": 0.7,
        "pan": -0.3, "mute": True, "solo": False,
    }


@pytest.mark.asyncio
async def test_get_mixer_state_no_tracks(mixer, mock_osc):
    mock_osc.query.side_effect = [
        [0.5],  # master volume
        [0],    # num_tracks = 0
    ]
    result = await mixer.get_mixer_state()
    assert result["master_volume"] == 0.5
    assert result["tracks"] == []


# --- Scene management ---


@pytest.mark.asyncio
async def test_list_scenes(mixer, mock_osc):
    mock_osc.query.side_effect = [
        [3],          # num_scenes
        ["Intro"],    # scene 0
        ["Verse"],    # scene 1
        ["Chorus"],   # scene 2
    ]
    result = await mixer.list_scenes()
    assert len(result) == 3
    assert result[0] == {"id": 0, "name": "Intro"}
    assert result[2] == {"id": 2, "name": "Chorus"}


@pytest.mark.asyncio
async def test_list_scenes_empty(mixer, mock_osc):
    mock_osc.query.side_effect = [[0]]
    result = await mixer.list_scenes()
    assert result == []


@pytest.mark.asyncio
async def test_list_scenes_fallback_name(mixer, mock_osc):
    mock_osc.query.side_effect = [[1], []]
    result = await mixer.list_scenes()
    assert result[0]["name"] == "Scene 0"


@pytest.mark.asyncio
async def test_fire_scene(mixer, mock_osc):
    await mixer.fire_scene(2)
    mock_osc.send.assert_called_with("/live/scene/fire", 2)


@pytest.mark.asyncio
async def test_create_scene_default(mixer, mock_osc):
    await mixer.create_scene()
    mock_osc.send.assert_called_with("/live/song/create_scene", -1)


@pytest.mark.asyncio
async def test_create_scene_at_index(mixer, mock_osc):
    await mixer.create_scene(index=3)
    mock_osc.send.assert_called_with("/live/song/create_scene", 3)


# --- Project info ---


@pytest.mark.asyncio
async def test_get_project_info(mixer, mock_osc):
    mock_osc.query.side_effect = [
        [128.0],     # tempo
        [4],         # sig numerator
        [4],         # sig denominator
        [2],         # num_tracks
        [3],         # num_scenes
        ["Vocals"],  # track 0 name
        ["Drums"],   # track 1 name
    ]
    result = await mixer.get_project_info()
    assert result["tempo"] == 128.0
    assert result["time_signature"] == "4/4"
    assert result["num_tracks"] == 2
    assert result["num_scenes"] == 3
    assert result["track_names"] == ["Vocals", "Drums"]


@pytest.mark.asyncio
async def test_get_project_info_defaults(mixer, mock_osc):
    mock_osc.query.side_effect = [[], [], [], [], []]
    result = await mixer.get_project_info()
    assert result["tempo"] == 120.0
    assert result["time_signature"] == "4/4"
    assert result["num_tracks"] == 0
    assert result["num_scenes"] == 0
    assert result["track_names"] == []
