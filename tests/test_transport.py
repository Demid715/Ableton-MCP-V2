"""Tests for transport controls."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from src.ableton_control.osc_client import AbletonOSCClient
from src.ableton_control.transport import TransportController


@pytest.fixture
def mock_osc():
    """Create a mock OSC client."""
    osc = MagicMock(spec=AbletonOSCClient)
    osc.send = MagicMock()
    osc.query = AsyncMock()
    return osc


@pytest.fixture
def transport(mock_osc):
    return TransportController(mock_osc)


@pytest.mark.asyncio
async def test_play(transport, mock_osc):
    await transport.play()
    mock_osc.send.assert_called_with("/live/song/start_playing")


@pytest.mark.asyncio
async def test_stop(transport, mock_osc):
    await transport.stop()
    mock_osc.send.assert_called_with("/live/song/stop_playing")


@pytest.mark.asyncio
async def test_record(transport, mock_osc):
    await transport.record()
    mock_osc.send.assert_called_with("/live/song/set/record_mode", 1)


@pytest.mark.asyncio
async def test_stop_record(transport, mock_osc):
    await transport.stop_record()
    mock_osc.send.assert_called_with("/live/song/set/record_mode", 0)


@pytest.mark.asyncio
async def test_set_tempo(transport, mock_osc):
    await transport.set_tempo(140.0)
    mock_osc.send.assert_called_with("/live/song/set/tempo", 140.0)


@pytest.mark.asyncio
async def test_set_tempo_validation(transport):
    with pytest.raises(ValueError, match="BPM must be"):
        await transport.set_tempo(10.0)
    with pytest.raises(ValueError, match="BPM must be"):
        await transport.set_tempo(1000.0)


@pytest.mark.asyncio
async def test_get_tempo(transport, mock_osc):
    mock_osc.query.return_value = [128.0]
    result = await transport.get_tempo()
    assert result == 128.0
    mock_osc.query.assert_called_with("/live/song/get/tempo")


@pytest.mark.asyncio
async def test_set_time_signature(transport, mock_osc):
    await transport.set_time_signature(3, 4)
    calls = mock_osc.send.call_args_list
    assert calls[-2][0] == ("/live/song/set/signature_numerator", 3)
    assert calls[-1][0] == ("/live/song/set/signature_denominator", 4)


@pytest.mark.asyncio
async def test_get_transport_state(transport, mock_osc):
    mock_osc.query.side_effect = [
        [120.0],   # tempo
        [1],       # is_playing
        [4.5],     # current_time
        [4],       # sig_num
        [4],       # sig_den
        [0],       # record_mode
    ]
    state = await transport.get_transport_state()
    assert state["tempo"] == 120.0
    assert state["is_playing"] is True
    assert state["is_recording"] is False
    assert state["current_time"] == 4.5
    assert state["signature_numerator"] == 4
    assert state["signature_denominator"] == 4
