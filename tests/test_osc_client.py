"""Tests for AbletonOSC client."""

import asyncio
from unittest.mock import MagicMock

import pytest

from src.ableton_control.osc_client import AbletonOSCClient
from src.shared.config import AbletonOSCConfig


@pytest.fixture
def config():
    """Test OSC config with non-standard ports to avoid conflicts."""
    return AbletonOSCConfig(host="127.0.0.1", send_port=19000, recv_port=19001, timeout=1.0)


@pytest.fixture
def client(config):
    """Create a client without starting the listener."""
    return AbletonOSCClient(config=config)


def test_client_creation(client, config):
    """Client initializes with correct config."""
    assert client._config.host == "127.0.0.1"
    assert client._config.send_port == 19000
    assert client._config.recv_port == 19001
    assert client._started is False


def test_client_default_config():
    """Client uses default config if none provided."""
    c = AbletonOSCClient()
    assert c._config.send_port == 11000
    assert c._config.recv_port == 11001


def test_send_calls_udp_client(client):
    """send() delegates to SimpleUDPClient.send_message."""
    client._client = MagicMock()
    client.send("/live/song/start_playing")
    client._client.send_message.assert_called_once_with("/live/song/start_playing", [])


def test_send_with_args(client):
    """send() passes arguments correctly."""
    client._client = MagicMock()
    client.send("/live/song/set/tempo", 128.0)
    client._client.send_message.assert_called_once_with("/live/song/set/tempo", [128.0])


@pytest.mark.asyncio
async def test_is_connected_returns_false_without_ableton(config):
    """is_connected returns False when Ableton is not running."""
    # Use a port that nothing listens on
    cfg = AbletonOSCConfig(host="127.0.0.1", send_port=19500, recv_port=19501, timeout=0.3)
    client = AbletonOSCClient(config=cfg)
    try:
        result = await client.is_connected()
        assert result is False
    finally:
        await client.stop()


@pytest.mark.asyncio
async def test_query_timeout(config):
    """query() raises TimeoutError when no response."""
    cfg = AbletonOSCConfig(host="127.0.0.1", send_port=19600, recv_port=19601, timeout=0.3)
    client = AbletonOSCClient(config=cfg)
    try:
        with pytest.raises(TimeoutError, match="Ableton not responding"):
            await client.query("/live/song/get/tempo", timeout=0.3)
    finally:
        await client.stop()


@pytest.mark.asyncio
async def test_handle_response_resolves_future(config):
    """_handle_response resolves pending future with correct data."""
    cfg = AbletonOSCConfig(host="127.0.0.1", send_port=19700, recv_port=19701, timeout=1.0)
    client = AbletonOSCClient(config=cfg)
    await client.start()

    try:
        loop = asyncio.get_running_loop()
        future: asyncio.Future = loop.create_future()
        client._pending["/live/song/get/tempo"] = future

        # Simulate Ableton response
        client._handle_response("/live/song/get/tempo", 120.0)

        assert future.done()
        assert future.result() == [120.0]
    finally:
        await client.stop()


@pytest.mark.asyncio
async def test_context_manager(config):
    """Client works as async context manager."""
    cfg = AbletonOSCConfig(host="127.0.0.1", send_port=19800, recv_port=19801)
    async with AbletonOSCClient(config=cfg) as client:
        assert client._started is True
    assert client._started is False


@pytest.mark.asyncio
async def test_stop_cancels_pending(config):
    """stop() cancels all pending futures."""
    cfg = AbletonOSCConfig(host="127.0.0.1", send_port=19900, recv_port=19901)
    client = AbletonOSCClient(config=cfg)
    await client.start()

    loop = asyncio.get_running_loop()
    future: asyncio.Future = loop.create_future()
    client._pending["/test"] = future

    await client.stop()
    assert future.cancelled()
    assert len(client._pending) == 0
