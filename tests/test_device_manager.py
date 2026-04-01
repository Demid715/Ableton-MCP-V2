"""Tests for device manager."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from src.ableton_control.device_manager import DeviceManager
from src.ableton_control.osc_client import AbletonOSCClient


@pytest.fixture
def mock_osc():
    osc = MagicMock(spec=AbletonOSCClient)
    osc.send = MagicMock()
    osc.query = AsyncMock()
    return osc


@pytest.fixture
def devices(mock_osc):
    return DeviceManager(mock_osc)


# --- list_track_devices ---


@pytest.mark.asyncio
async def test_list_track_devices_returns_all(devices, mock_osc):
    mock_osc.query.side_effect = [
        [2],              # num_devices
        ["EQ Eight"],     # device 0 name
        ["Compressor"],   # device 1 name
    ]
    result = await devices.list_track_devices(0)
    assert len(result) == 2
    assert result[0] == {"id": 0, "name": "EQ Eight"}
    assert result[1] == {"id": 1, "name": "Compressor"}


@pytest.mark.asyncio
async def test_list_track_devices_empty(devices, mock_osc):
    mock_osc.query.side_effect = [[0]]
    result = await devices.list_track_devices(1)
    assert result == []


@pytest.mark.asyncio
async def test_list_track_devices_fallback_name(devices, mock_osc):
    mock_osc.query.side_effect = [
        [1],  # num_devices
        [],   # empty name response
    ]
    result = await devices.list_track_devices(0)
    assert result[0]["name"] == "Device 0"


# --- get_device_parameters ---


@pytest.mark.asyncio
async def test_get_device_parameters(devices, mock_osc):
    mock_osc.query.side_effect = [
        ["Frequency", "Gain", "Q"],  # names
        [0.5, 0.8, 0.3],            # values
    ]
    result = await devices.get_device_parameters(0, 0)
    assert len(result) == 3
    assert result[0] == {"id": 0, "name": "Frequency", "value": 0.5, "min": 0.0, "max": 1.0}
    assert result[1] == {"id": 1, "name": "Gain", "value": 0.8, "min": 0.0, "max": 1.0}
    assert result[2] == {"id": 2, "name": "Q", "value": 0.3, "min": 0.0, "max": 1.0}


@pytest.mark.asyncio
async def test_get_device_parameters_empty(devices, mock_osc):
    mock_osc.query.side_effect = [[], []]
    result = await devices.get_device_parameters(0, 0)
    assert result == []


@pytest.mark.asyncio
async def test_get_device_parameters_missing_values(devices, mock_osc):
    mock_osc.query.side_effect = [
        ["Frequency", "Gain"],  # 2 names
        [0.5],                  # only 1 value
    ]
    result = await devices.get_device_parameters(0, 0)
    assert result[0]["value"] == 0.5
    assert result[1]["value"] == 0.0  # fallback


# --- set_device_parameter ---


@pytest.mark.asyncio
async def test_set_device_parameter(devices, mock_osc):
    await devices.set_device_parameter(0, 1, 2, 0.7)
    mock_osc.send.assert_called_with("/live/device/set/parameter/value", 0, 1, 2, 0.7)


@pytest.mark.asyncio
async def test_set_device_parameter_clamp_high(devices, mock_osc):
    await devices.set_device_parameter(0, 0, 0, 1.5)
    mock_osc.send.assert_called_with("/live/device/set/parameter/value", 0, 0, 0, 1.5)


@pytest.mark.asyncio
async def test_set_device_parameter_clamp_low(devices, mock_osc):
    await devices.set_device_parameter(0, 0, 0, -0.3)
    mock_osc.send.assert_called_with("/live/device/set/parameter/value", 0, 0, 0, -0.3)


# --- add_device ---


@pytest.mark.asyncio
async def test_add_device(devices, mock_osc):
    await devices.add_device(0, "Audio Effects/EQ Eight")
    mock_osc.send.assert_called_with("/live/track/add_device", 0, "Audio Effects/EQ Eight")


# --- remove_device ---


@pytest.mark.asyncio
async def test_remove_device(devices, mock_osc):
    await devices.remove_device(1, 2)
    mock_osc.send.assert_called_with("/live/track/delete_device", 1, 2)


# --- enable / disable ---


@pytest.mark.asyncio
async def test_enable_device(devices, mock_osc):
    await devices.enable_device(0, 1)
    mock_osc.send.assert_called_with("/live/device/set/is_enabled", 0, 1, 1)


@pytest.mark.asyncio
async def test_disable_device(devices, mock_osc):
    await devices.disable_device(0, 1)
    mock_osc.send.assert_called_with("/live/device/set/is_enabled", 0, 1, 0)
