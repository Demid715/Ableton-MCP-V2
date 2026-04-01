"""Tests for Task 4: Device Configure Mode — Full Parameter Access.

Tests cover:
1. Remote Script device.py endpoints for full params and configure
2. DeviceManager client methods
3. MCP tool registration
4. Live integration (require Ableton running)
"""

import os

import pytest

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
REMOTE_SCRIPT_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "remote_script",
    "AbletonMCP",
)
ABLETONMCP_MODULE_DIR = os.path.join(REMOTE_SCRIPT_DIR, "abletonmcp")
SRC_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "src", "ableton_control",
)


# ===========================================================================
# Test: Remote Script structure
# ===========================================================================
class TestDeviceConfigureRemoteScript:
    """Verify device.py has new endpoints."""

    def test_parameters_full_endpoint(self):
        filepath = os.path.join(ABLETONMCP_MODULE_DIR, "device.py")
        with open(filepath) as f:
            content = f.read()
        assert "/live/device/get/parameters/full" in content

    def test_configure_list_endpoint(self):
        filepath = os.path.join(ABLETONMCP_MODULE_DIR, "device.py")
        with open(filepath) as f:
            content = f.read()
        assert "/live/device/get/configure/list" in content

    def test_is_enabled_endpoint(self):
        filepath = os.path.join(ABLETONMCP_MODULE_DIR, "device.py")
        with open(filepath) as f:
            content = f.read()
        assert "/live/device/set/is_enabled" in content

    def test_json_import(self):
        filepath = os.path.join(ABLETONMCP_MODULE_DIR, "device.py")
        with open(filepath) as f:
            content = f.read()
        assert "import json" in content

    def test_device_compiles(self):
        filepath = os.path.join(ABLETONMCP_MODULE_DIR, "device.py")
        with open(filepath) as f:
            code = f.read()
        compile(code, filepath, "exec")


# ===========================================================================
# Test: Client-side structure
# ===========================================================================
class TestDeviceConfigureClient:
    """Verify DeviceManager methods and MCP tools."""

    def test_get_parameters_full_method(self):
        filepath = os.path.join(SRC_DIR, "device_manager.py")
        with open(filepath) as f:
            content = f.read()
        assert "async def get_parameters_full" in content

    def test_get_configure_list_method(self):
        filepath = os.path.join(SRC_DIR, "device_manager.py")
        with open(filepath) as f:
            content = f.read()
        assert "async def get_configure_list" in content

    def test_mcp_tools_registered(self):
        filepath = os.path.join(SRC_DIR, "server.py")
        with open(filepath) as f:
            content = f.read()
        assert "def get_device_parameters_full" in content
        assert "def get_device_configure_list" in content

    def test_mcp_tools_safe_wrapped(self):
        filepath = os.path.join(SRC_DIR, "server.py")
        with open(filepath) as f:
            content = f.read()
        assert "_safe(_devices.get_parameters_full" in content
        assert "_safe(_devices.get_configure_list" in content


# ===========================================================================
# Test: Live integration (require Ableton running)
# ===========================================================================
class TestDeviceConfigureLiveIntegration:
    """Integration tests requiring Ableton Live with AbletonMCP."""

    @pytest.fixture
    def client(self):
        try:
            from src.ableton_control.osc_client import AbletonOSCClient
            from src.shared.config import AbletonOSCConfig
        except ImportError:
            pytest.skip("MCP server modules not available")
            return

        import asyncio

        config = AbletonOSCConfig(
            host="127.0.0.1", send_port=11000, recv_port=11001, timeout=5.0,
        )
        client = AbletonOSCClient(config=config)

        try:
            connected = asyncio.get_event_loop().run_until_complete(client.is_connected())
        except Exception:
            pytest.skip("Ableton not running or AbletonMCP not loaded")
            return

        if not connected:
            pytest.skip("Ableton not running or AbletonMCP not loaded")
            return

        yield client

        asyncio.get_event_loop().run_until_complete(client.stop())

    @pytest.fixture
    def devices(self, client):
        from src.ableton_control.device_manager import DeviceManager

        return DeviceManager(client)

    def _run(self, coro):
        import asyncio

        return asyncio.get_event_loop().run_until_complete(coro)

    def _find_device_track(self, client, class_name_prefix):
        """Find first track with a device matching class_name prefix."""
        import json

        num = self._run(client.query("/live/song/get/num_tracks"))
        for t in range(int(num[0])):
            try:
                result = self._run(
                    client.query(
                        "/live/device/get/parameters/full", t, 0, timeout=2.0,
                    ),
                )
                if result and isinstance(result[0], str):
                    data = json.loads(result[0])
                    if data.get("class_name", "").startswith(class_name_prefix):
                        return t, data
            except (TimeoutError, Exception):
                continue
        return None, None

    def test_full_params_native(self, client, devices):
        """Wavetable / native instrument has >= 80 parameters."""
        # Find a native instrument track (InstrumentVector = Wavetable)
        track_id, data = self._find_device_track(client, "Instrument")
        if track_id is None:
            pytest.skip("No native instrument found in session")
            return

        full = self._run(devices.get_parameters_full(track_id, 0))
        assert full["param_count"] >= 80, (
            f"Expected >= 80 params for {full['device_name']}, got {full['param_count']}"
        )
        # Verify parameter structure
        p = full["parameters"][0]
        assert "id" in p
        assert "name" in p
        assert "value" in p
        assert "min" in p
        assert "max" in p
        assert "is_quantized" in p

    def test_full_params_vst(self, client, devices):
        """VST plugin has >= 1 parameter (at least Device On)."""
        track_id, data = self._find_device_track(client, "PluginDevice")
        if track_id is None:
            pytest.skip("No VST plugin found in session")
            return

        full = self._run(devices.get_parameters_full(track_id, 0))
        assert full["param_count"] >= 1, (
            f"Expected >= 1 param for VST {full['device_name']}, got {full['param_count']}"
        )
        # First param should be Device On
        assert full["parameters"][0]["name"] == "Device On"

    def test_configure_list_shows_is_plugin(self, client, devices):
        """Configure list for VST shows is_plugin=True."""
        track_id, data = self._find_device_track(client, "PluginDevice")
        if track_id is None:
            pytest.skip("No VST plugin found in session")
            return

        cfg = self._run(devices.get_configure_list(track_id, 0))
        assert cfg["is_plugin"] is True
        assert cfg["configured_count"] >= 1

    def test_configure_list_native_not_plugin(self, client, devices):
        """Configure list for native device shows is_plugin=False."""
        track_id, data = self._find_device_track(client, "Instrument")
        if track_id is None:
            pytest.skip("No native instrument found in session")
            return

        cfg = self._run(devices.get_configure_list(track_id, 0))
        assert cfg["is_plugin"] is False
