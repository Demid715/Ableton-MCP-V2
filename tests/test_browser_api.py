"""Tests for Task 2: Browser API — List Plugins & Instruments.

Tests cover:
1. Remote Script browser.py structure and endpoints
2. BrowserManager client-side class
3. OSC chunked protocol handling
4. Live integration tests (require Ableton running)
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


# ===========================================================================
# Test: Remote Script browser.py structure
# ===========================================================================
class TestBrowserRemoteScript:
    """Verify browser.py exists and registers all required endpoints."""

    def test_browser_file_exists(self):
        filepath = os.path.join(ABLETONMCP_MODULE_DIR, "browser.py")
        assert os.path.isfile(filepath)

    def test_browser_compiles(self):
        filepath = os.path.join(ABLETONMCP_MODULE_DIR, "browser.py")
        with open(filepath) as f:
            code = f.read()
        compile(code, filepath, "exec")

    def test_browser_has_chunked_protocol(self):
        filepath = os.path.join(ABLETONMCP_MODULE_DIR, "browser.py")
        with open(filepath) as f:
            content = f.read()
        assert "_send_chunked" in content, "Chunked sending method missing"
        assert "MAX_CHUNK_BYTES" in content, "Chunk size constant missing"
        assert '"__END__"' in content, "End marker missing"

    def test_browser_endpoints_registered(self):
        filepath = os.path.join(ABLETONMCP_MODULE_DIR, "browser.py")
        with open(filepath) as f:
            content = f.read()
        required_endpoints = [
            "/live/browser/plugins/list",
            "/live/browser/instruments/list",
            "/live/browser/audio_effects/list",
            "/live/browser/midi_effects/list",
            "/live/browser/search",
            "/live/browser/plugins/count",
        ]
        for ep in required_endpoints:
            assert ep in content, f"Endpoint {ep} not found in browser.py"

    def test_browser_handler_class(self):
        filepath = os.path.join(ABLETONMCP_MODULE_DIR, "browser.py")
        with open(filepath) as f:
            content = f.read()
        assert "class BrowserHandler" in content
        assert "AbletonMCPHandler" in content

    def test_browser_imported_in_init(self):
        init_path = os.path.join(ABLETONMCP_MODULE_DIR, "__init__.py")
        with open(init_path) as f:
            content = f.read()
        assert "BrowserHandler" in content

    def test_browser_registered_in_manager(self):
        manager_path = os.path.join(REMOTE_SCRIPT_DIR, "manager.py")
        with open(manager_path) as f:
            content = f.read()
        assert "BrowserHandler" in content


# ===========================================================================
# Test: BrowserManager client structure
# ===========================================================================
class TestBrowserManagerStructure:
    """Verify BrowserManager and MCP tool registration."""

    def test_browser_manager_exists(self):
        filepath = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "src", "ableton_control", "browser_manager.py",
        )
        assert os.path.isfile(filepath)

    def test_browser_manager_compiles(self):
        filepath = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "src", "ableton_control", "browser_manager.py",
        )
        with open(filepath) as f:
            code = f.read()
        compile(code, filepath, "exec")

    def test_browser_manager_methods(self):
        filepath = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "src", "ableton_control", "browser_manager.py",
        )
        with open(filepath) as f:
            content = f.read()
        methods = [
            "list_plugins", "list_instruments", "list_audio_effects",
            "list_midi_effects", "search", "get_plugins_count",
        ]
        for method in methods:
            assert f"async def {method}" in content, f"Method {method} missing"

    def test_browser_tools_in_server(self):
        filepath = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "src", "ableton_control", "server.py",
        )
        with open(filepath) as f:
            content = f.read()
        tools = [
            "browser_list_plugins", "browser_list_instruments",
            "browser_list_audio_effects", "browser_list_midi_effects",
            "browser_search", "browser_plugins_count",
        ]
        for tool in tools:
            assert f"def {tool}" in content, f"Tool {tool} not in server.py"

    def test_browser_tools_safe_wrapped(self):
        filepath = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "src", "ableton_control", "server.py",
        )
        with open(filepath) as f:
            content = f.read()
        # All browser tools should use _safe()
        assert content.count("_safe(_browser.") >= 6, "Not all browser tools are _safe() wrapped"


# ===========================================================================
# Test: OSC chunked protocol
# ===========================================================================
class TestOSCChunkedProtocol:
    """Verify query_chunked method exists in OSC client."""

    def test_osc_client_has_query_chunked(self):
        filepath = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "src", "ableton_control", "osc_client.py",
        )
        with open(filepath) as f:
            content = f.read()
        assert "async def query_chunked" in content
        assert "__END__" in content
        assert "json.loads" in content


# ===========================================================================
# Test: Live integration (require Ableton running)
# ===========================================================================
class TestBrowserLiveIntegration:
    """Integration tests that require Ableton Live running with AbletonMCP."""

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
            host="127.0.0.1", send_port=11000, recv_port=11001, timeout=2.0,
        )
        client = AbletonOSCClient(config=config)

        # Check if Ableton is running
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

    def test_browser_plugins_list(self, client):
        """Non-empty list, >= 500 items."""
        import asyncio

        from src.ableton_control.browser_manager import BrowserManager

        browser = BrowserManager(client)
        plugins = asyncio.get_event_loop().run_until_complete(browser.list_plugins())
        assert isinstance(plugins, list)
        assert len(plugins) >= 500, f"Expected >= 500 plugins, got {len(plugins)}"
        # Each item should have name and uri
        for p in plugins[:5]:
            assert "name" in p, f"Plugin missing 'name': {p}"
            assert "uri" in p, f"Plugin missing 'uri': {p}"

    def test_browser_instruments_list(self, client):
        """Contains Wavetable."""
        import asyncio

        from src.ableton_control.browser_manager import BrowserManager

        browser = BrowserManager(client)
        instruments = asyncio.get_event_loop().run_until_complete(browser.list_instruments())
        assert isinstance(instruments, list)
        names = [i["name"] for i in instruments]
        assert any("Wavetable" in n for n in names), f"Wavetable not found. Got: {names[:20]}"

    def test_browser_search_finds_plugin(self, client):
        """'Serum' → result with name and uri."""
        import asyncio

        from src.ableton_control.browser_manager import BrowserManager

        browser = BrowserManager(client)
        results = asyncio.get_event_loop().run_until_complete(browser.search("Serum"))
        assert isinstance(results, list)
        assert len(results) > 0, "Search for 'Serum' returned no results"
        assert "name" in results[0]
        assert "uri" in results[0]

    def test_browser_search_no_result(self, client):
        """'NonExistentPlugin123' → empty list."""
        import asyncio

        from src.ableton_control.browser_manager import BrowserManager

        browser = BrowserManager(client)
        results = asyncio.get_event_loop().run_until_complete(
            browser.search("NonExistentPlugin123"),
        )
        assert isinstance(results, list)
        assert len(results) == 0
