"""Browser manager — access Ableton's browser via OSC (plugins, instruments, effects).

Communicates with the BrowserHandler in the AbletonMCP Remote Script.
Uses chunked OSC protocol for large responses (plugin lists).
"""

from typing import Any

from src.ableton_control.osc_client import AbletonOSCClient
from src.shared.logger import get_logger

logger = get_logger(__name__)


class BrowserManager:
    """Manages Ableton browser operations via OSC."""

    def __init__(self, osc: AbletonOSCClient) -> None:
        self._osc = osc

    async def list_plugins(self) -> list[dict[str, Any]]:
        """List all plugins (VST, AU, native) from Ableton's browser.

        Returns:
            List of {name, uri, type} dicts.
        """
        return await self._osc.query_chunked("/live/browser/plugins/list")

    async def list_instruments(self) -> list[dict[str, Any]]:
        """List all instruments from Ableton's browser.

        Returns:
            List of {name, uri, type} dicts.
        """
        return await self._osc.query_chunked("/live/browser/instruments/list")

    async def list_audio_effects(self) -> list[dict[str, Any]]:
        """List all audio effects from Ableton's browser.

        Returns:
            List of {name, uri, type} dicts.
        """
        return await self._osc.query_chunked("/live/browser/audio_effects/list")

    async def list_midi_effects(self) -> list[dict[str, Any]]:
        """List all MIDI effects from Ableton's browser.

        Returns:
            List of {name, uri, type} dicts.
        """
        return await self._osc.query_chunked("/live/browser/midi_effects/list")

    async def search(self, query: str) -> list[dict[str, Any]]:
        """Search across all browser categories.

        Args:
            query: Search term (case-insensitive substring match).

        Returns:
            List of {name, uri, type} matching items.
        """
        import json

        result = await self._osc.query("/live/browser/search", query)
        if result and isinstance(result[0], str):
            parsed = json.loads(result[0])
            if isinstance(parsed, list):
                return parsed
            if isinstance(parsed, dict) and "error" in parsed:
                raise RuntimeError(parsed["error"])
        return []

    async def load_plugin(self, track_id: int, name_or_uri: str) -> dict[str, Any]:
        """Load a plugin/instrument/effect on a track by name or URI.

        Searches all browser categories (instruments, plugins, audio_effects,
        midi_effects), selects the target track, and loads via browser.load_item().

        Args:
            track_id: Track index to load the plugin on.
            name_or_uri: Plugin name (e.g., "Wavetable") or browser URI.

        Returns:
            Dict with {status, name, track_id} on success, or {error} on failure.

        Raises:
            RuntimeError: If plugin not found or load fails.
        """
        import json

        result = await self._osc.query(
            "/live/browser/load_plugin", track_id, name_or_uri, timeout=10.0,
        )
        if result and isinstance(result[0], str):
            parsed = json.loads(result[0])
            if isinstance(parsed, dict):
                if "error" in parsed:
                    raise RuntimeError(parsed["error"])
                return parsed
        return {"error": "unexpected response"}

    async def get_plugins_count(self) -> int:
        """Get the number of available plugins without fetching the full list.

        Returns:
            Plugin count, or -1 on error.
        """
        result = await self._osc.query("/live/browser/plugins/count")
        if result and isinstance(result[0], (int, float)):
            return int(result[0])
        return -1
