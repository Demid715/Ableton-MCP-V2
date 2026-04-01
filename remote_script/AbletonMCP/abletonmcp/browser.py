import Live
import json
from typing import Tuple, Any
from .handler import AbletonMCPHandler


class BrowserHandler(AbletonMCPHandler):
    """
    Handler for Ableton Browser API.

    Provides OSC endpoints for listing plugins, instruments, effects,
    and searching the browser.

    Due to UDP datagram size limits (~65KB), large lists are sent in chunks.
    Protocol: first message is total count, then chunks of items as JSON arrays.
    Final message is "__END__" marker.

    Client should collect all chunks until "__END__" is received.
    """

    # Max bytes per UDP datagram (conservative, well under 65KB)
    MAX_CHUNK_BYTES = 40000

    def __init__(self, manager):
        super().__init__(manager)
        self.class_identifier = "browser"

    @property
    def browser(self):
        return Live.Application.get_application().browser

    def _find_item_by_name(self, parent, name, depth=0, max_depth=5):
        """
        Recursively search for a loadable browser item by name.
        First tries exact match (case-insensitive), then substring contains.
        Returns the first matching BrowserItem, or None.
        """
        if depth > max_depth:
            return None

        name_lower = name.lower()
        # Two-pass: exact match first, then contains
        for match_fn in [
            lambda n: n == name_lower,
            lambda n: name_lower in n,
        ]:
            result = self._find_item_by_name_pass(parent, match_fn, depth, max_depth)
            if result is not None:
                return result
        return None

    def _find_item_by_name_pass(self, parent, match_fn, depth=0, max_depth=5):
        """Single pass of name search with a given match function."""
        if depth > max_depth:
            return None
        try:
            for child in parent.children:
                if child.is_loadable and match_fn(child.name.lower()):
                    return child
                if child.is_folder and depth < max_depth:
                    result = self._find_item_by_name_pass(child, match_fn, depth + 1, max_depth)
                    if result is not None:
                        return result
        except Exception as e:
            self.logger.warning("Browser search error at depth %d: %s" % (depth, e))
        return None

    def _find_item_by_uri(self, parent, uri, depth=0, max_depth=5):
        """
        Recursively search for a browser item by URI.
        Returns the matching BrowserItem, or None.
        """
        if depth > max_depth:
            return None
        try:
            for child in parent.children:
                if hasattr(child, 'uri') and child.uri == uri:
                    return child
                if child.is_folder and depth < max_depth:
                    result = self._find_item_by_uri(child, uri, depth + 1, max_depth)
                    if result is not None:
                        return result
        except Exception as e:
            self.logger.warning("Browser URI search error at depth %d: %s" % (depth, e))
        return None

    def _collect_items(self, parent, items=None, depth=0, max_depth=5):
        """
        Recursively collect browser items from a BrowserItem tree.
        Returns list of (name, uri) tuples (only loadable items).
        """
        if items is None:
            items = []
        if depth > max_depth:
            return items

        try:
            for child in parent.children:
                if child.is_loadable:
                    items.append((child.name, child.uri))
                if child.is_folder and depth < max_depth:
                    self._collect_items(child, items, depth + 1, max_depth)
        except Exception as e:
            self.logger.warning("Browser traversal error at depth %d: %s" % (depth, e))

        return items

    def _send_chunked(self, address, items, item_type):
        """
        Send a list of items in chunks that fit within UDP limits.
        First sends count, then JSON chunks, then __END__ marker.
        """
        # Send total count first
        self.osc_server.send(address, (len(items),))

        # Build chunks that fit within UDP limit
        chunk = []
        chunk_size = 0
        for name, uri in items:
            item = {"name": name, "uri": uri, "type": item_type}
            item_json = json.dumps(item)
            estimated_size = chunk_size + len(item_json) + 10  # overhead for array syntax

            if estimated_size > self.MAX_CHUNK_BYTES and chunk:
                # Send current chunk
                self.osc_server.send(address, (json.dumps(chunk),))
                chunk = []
                chunk_size = 0

            chunk.append(item)
            chunk_size += len(item_json) + 2  # comma + space

        # Send remaining chunk
        if chunk:
            self.osc_server.send(address, (json.dumps(chunk),))

        # Send end marker
        self.osc_server.send(address, ("__END__",))

    def init_api(self):
        # ----------------------------------------------------------------
        # /browser/plugins/list — all plugins (VST, AU, native)
        # Chunked response: count → JSON chunks → __END__
        # ----------------------------------------------------------------
        def browser_plugins_list(params):
            try:
                browser = self.browser
                items = self._collect_items(browser.plugins)
                self._send_chunked("/live/browser/plugins/list", items, "plugin")
            except Exception as e:
                self.logger.error("browser/plugins/list error: %s" % e)
                self.osc_server.send("/live/browser/plugins/list",
                                     (json.dumps({"error": str(e)}),))

        self.osc_server.add_handler("/live/browser/plugins/list", browser_plugins_list)

        # ----------------------------------------------------------------
        # /browser/instruments/list — Ableton instruments
        # ----------------------------------------------------------------
        def browser_instruments_list(params):
            try:
                browser = self.browser
                items = self._collect_items(browser.instruments)
                self._send_chunked("/live/browser/instruments/list", items, "instrument")
            except Exception as e:
                self.logger.error("browser/instruments/list error: %s" % e)
                self.osc_server.send("/live/browser/instruments/list",
                                     (json.dumps({"error": str(e)}),))

        self.osc_server.add_handler("/live/browser/instruments/list", browser_instruments_list)

        # ----------------------------------------------------------------
        # /browser/audio_effects/list — Ableton audio effects
        # ----------------------------------------------------------------
        def browser_audio_effects_list(params):
            try:
                browser = self.browser
                items = self._collect_items(browser.audio_effects)
                self._send_chunked("/live/browser/audio_effects/list", items, "audio_effect")
            except Exception as e:
                self.logger.error("browser/audio_effects/list error: %s" % e)
                self.osc_server.send("/live/browser/audio_effects/list",
                                     (json.dumps({"error": str(e)}),))

        self.osc_server.add_handler("/live/browser/audio_effects/list", browser_audio_effects_list)

        # ----------------------------------------------------------------
        # /browser/midi_effects/list — Ableton MIDI effects
        # ----------------------------------------------------------------
        def browser_midi_effects_list(params):
            try:
                browser = self.browser
                items = self._collect_items(browser.midi_effects)
                self._send_chunked("/live/browser/midi_effects/list", items, "midi_effect")
            except Exception as e:
                self.logger.error("browser/midi_effects/list error: %s" % e)
                self.osc_server.send("/live/browser/midi_effects/list",
                                     (json.dumps({"error": str(e)}),))

        self.osc_server.add_handler("/live/browser/midi_effects/list", browser_midi_effects_list)

        # ----------------------------------------------------------------
        # /browser/search [query] — search across all browser categories
        # Returns JSON (small result set, fits in one datagram)
        # ----------------------------------------------------------------
        def browser_search(params):
            if not params:
                return (json.dumps({"error": "query parameter required"}),)
            query = str(params[0]).lower()
            try:
                browser = self.browser
                results = []
                categories = [
                    (browser.plugins, "plugin"),
                    (browser.instruments, "instrument"),
                    (browser.audio_effects, "audio_effect"),
                    (browser.midi_effects, "midi_effect"),
                ]
                for root, item_type in categories:
                    items = self._collect_items(root, max_depth=3)
                    for name, uri in items:
                        if query in name.lower():
                            results.append({
                                "name": name,
                                "uri": uri,
                                "type": item_type,
                            })
                return (json.dumps(results),)
            except Exception as e:
                self.logger.error("browser/search error: %s" % e)
                return (json.dumps({"error": str(e)}),)

        self.osc_server.add_handler("/live/browser/search", browser_search)

        # ----------------------------------------------------------------
        # /browser/plugins/count — quick count without full list
        # ----------------------------------------------------------------
        def browser_plugins_count(params):
            try:
                items = self._collect_items(self.browser.plugins)
                return (len(items),)
            except Exception as e:
                self.logger.error("browser/plugins/count error: %s" % e)
                return (-1,)

        self.osc_server.add_handler("/live/browser/plugins/count", browser_plugins_count)

        # ----------------------------------------------------------------
        # /browser/load_plugin [track_id, name_or_uri] — load plugin on track
        # Searches all browser categories, selects track, loads via browser.load_item()
        # Returns JSON: {"status": "ok", "name": "...", "track_id": N} or {"error": "..."}
        # ----------------------------------------------------------------
        def browser_load_plugin(params):
            if len(params) < 2:
                return (json.dumps({"error": "requires track_id and plugin name/uri"}),)
            track_id = int(params[0])
            name_or_uri = str(params[1])
            try:
                browser = self.browser
                song = self.song

                # Validate track_id
                if track_id < 0 or track_id >= len(song.tracks):
                    return (json.dumps({"error": "track_id %d out of range (0-%d)" % (
                        track_id, len(song.tracks) - 1)}),)

                # Search all categories for the item
                item = None
                categories = [
                    browser.instruments,
                    browser.plugins,
                    browser.audio_effects,
                    browser.midi_effects,
                ]

                # First try URI match
                for root in categories:
                    item = self._find_item_by_uri(root, name_or_uri)
                    if item is not None:
                        break

                # Fallback to name match
                if item is None:
                    for root in categories:
                        item = self._find_item_by_name(root, name_or_uri)
                        if item is not None:
                            break

                if item is None:
                    return (json.dumps({"error": "plugin not found: %s" % name_or_uri}),)

                if not item.is_loadable:
                    return (json.dumps({"error": "item not loadable: %s" % name_or_uri}),)

                # Select target track
                song.view.selected_track = song.tracks[track_id]

                # Load the item
                browser.load_item(item)

                self.logger.info("Loaded '%s' on track %d" % (item.name, track_id))
                return (json.dumps({
                    "status": "ok",
                    "name": item.name,
                    "track_id": track_id,
                }),)

            except Exception as e:
                self.logger.error("browser/load_plugin error: %s" % e)
                return (json.dumps({"error": str(e)}),)

        self.osc_server.add_handler("/live/browser/load_plugin", browser_load_plugin)
