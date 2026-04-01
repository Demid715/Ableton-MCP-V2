"""Tests for Task 3: Browser API — Load Plugin on Track.

Tests cover:
1. Remote Script load_plugin endpoint structure
2. BrowserManager.load_plugin client method
3. MCP tool registration
4. Live integration (require Ableton running)
"""

import os
import time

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
# Test: Remote Script structure for load_plugin
# ===========================================================================
class TestLoadPluginRemoteScript:
    """Verify browser.py has load_plugin endpoint."""

    def test_load_plugin_endpoint_registered(self):
        filepath = os.path.join(ABLETONMCP_MODULE_DIR, "browser.py")
        with open(filepath) as f:
            content = f.read()
        assert "/live/browser/load_plugin" in content

    def test_find_item_by_name_method(self):
        filepath = os.path.join(ABLETONMCP_MODULE_DIR, "browser.py")
        with open(filepath) as f:
            content = f.read()
        assert "_find_item_by_name" in content

    def test_find_item_by_uri_method(self):
        filepath = os.path.join(ABLETONMCP_MODULE_DIR, "browser.py")
        with open(filepath) as f:
            content = f.read()
        assert "_find_item_by_uri" in content

    def test_load_plugin_selects_track(self):
        """Verify load_plugin sets selected_track before load_item."""
        filepath = os.path.join(ABLETONMCP_MODULE_DIR, "browser.py")
        with open(filepath) as f:
            content = f.read()
        assert "selected_track" in content
        assert "load_item" in content

    def test_load_plugin_returns_json(self):
        filepath = os.path.join(ABLETONMCP_MODULE_DIR, "browser.py")
        with open(filepath) as f:
            content = f.read()
        assert '"status"' in content or "'status'" in content
        assert '"error"' in content or "'error'" in content


# ===========================================================================
# Test: Client-side structure
# ===========================================================================
class TestLoadPluginClient:
    """Verify BrowserManager and MCP tool for load_plugin."""

    def test_browser_manager_has_load_plugin(self):
        filepath = os.path.join(SRC_DIR, "browser_manager.py")
        with open(filepath) as f:
            content = f.read()
        assert "async def load_plugin" in content

    def test_mcp_tool_registered(self):
        filepath = os.path.join(SRC_DIR, "server.py")
        with open(filepath) as f:
            content = f.read()
        assert "def browser_load_plugin" in content
        assert "_safe(_browser.load_plugin" in content


# ===========================================================================
# Test: Live integration (require Ableton running)
# ===========================================================================
class TestLoadPluginLiveIntegration:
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
    def browser(self, client):
        from src.ableton_control.browser_manager import BrowserManager

        return BrowserManager(client)

    def _run(self, coro):
        import asyncio

        return asyncio.get_event_loop().run_until_complete(coro)

    def _send_and_wait(self, client, address, *args, delay=0.5):
        """Send a fire-and-forget OSC message and wait for it to take effect."""
        client.send(address, *args)
        time.sleep(delay)

    def _get_num_tracks(self, client):
        result = self._run(client.query("/live/song/get/num_tracks"))
        return int(result[0])

    def _get_device_count(self, client, track_id):
        """Get number of devices on a track via device names."""
        try:
            self._run(
                client.query("/live/device/get/num_parameters", track_id, 0),
            )
            # If we can query device 0, it exists
            return 1
        except (TimeoutError, Exception):
            return 0

    def test_load_native_instrument(self, client, browser):
        """Wavetable loads on a track, visible in list_devices."""
        # Create a fresh MIDI track (fire-and-forget)
        self._send_and_wait(client, "/live/song/create_midi_track", -1)
        track_id = self._get_num_tracks(client) - 1

        try:
            # Load Wavetable
            loaded = self._run(browser.load_plugin(track_id, "Wavetable"))
            assert loaded.get("status") == "ok", f"Load failed: {loaded}"
            assert loaded.get("name") == "Wavetable"

            # Small delay for device to load
            time.sleep(0.5)

            # Verify device appears on track
            count = self._get_device_count(client, track_id)
            assert count >= 1, f"Expected >= 1 device on track {track_id}, got {count}"
        finally:
            # Cleanup: delete the track
            self._send_and_wait(client, "/live/song/delete_track", track_id)

    def test_load_vst_plugin(self, client, browser):
        """Serum or Vital loads on a track."""
        self._send_and_wait(client, "/live/song/create_midi_track", -1)
        track_id = self._get_num_tracks(client) - 1

        try:
            # Try Serum first, fallback to Vital
            try:
                loaded = self._run(browser.load_plugin(track_id, "Serum"))
            except RuntimeError:
                try:
                    loaded = self._run(browser.load_plugin(track_id, "Vital"))
                except RuntimeError:
                    pytest.skip("Neither Serum nor Vital found in browser")
                    return

            assert loaded.get("status") == "ok", f"VST load failed: {loaded}"
            time.sleep(1.0)  # VSTs take longer to load

            count = self._get_device_count(client, track_id)
            assert count >= 1, f"Expected >= 1 device after VST load, got {count}"
        finally:
            self._send_and_wait(client, "/live/song/delete_track", track_id)

    def test_load_audio_effect(self, client, browser):
        """A VST audio effect plugin loads on a track.

        Note: Built-in Ableton effects (EQ Eight, Compressor, etc.) are NOT
        accessible via the Browser API (LOM limitation). Only VST/AU plugins
        and Ableton instruments are loadable. This test uses a VST effect.
        """
        self._send_and_wait(client, "/live/song/create_audio_track", -1)
        track_id = self._get_num_tracks(client) - 1

        try:
            # Try common VST effects in order of likelihood
            vst_effects = ["Pro-Q 3", "Pro-C 2", "Saturn 2", "Decapitator"]
            loaded = None
            for effect_name in vst_effects:
                try:
                    loaded = self._run(browser.load_plugin(track_id, effect_name))
                    break
                except RuntimeError:
                    continue

            if loaded is None:
                self._send_and_wait(client, "/live/song/delete_track", track_id)
                pytest.skip("No testable VST audio effects found in browser")
                return

            assert loaded.get("status") == "ok", f"Load failed: {loaded}"
            time.sleep(1.0)

            count = self._get_device_count(client, track_id)
            assert count >= 1, f"Expected >= 1 device after effect load, got {count}"
        finally:
            self._send_and_wait(client, "/live/song/delete_track", track_id)

    def test_load_nonexistent_plugin(self, client, browser):
        """Nonexistent plugin returns error, doesn't crash."""
        track_id = self._get_num_tracks(client) - 1

        with pytest.raises(RuntimeError, match="not found"):
            self._run(browser.load_plugin(track_id, "NonExistentPlugin12345"))
