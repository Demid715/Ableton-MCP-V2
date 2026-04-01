"""Tests for Sound Catalog MCP Server (Task 25)."""

from src.sound_catalog.server import mcp as catalog_mcp

EXPECTED_TOOLS = [
    # Scanning (4)
    "scan_all_presets_deep",
    "scan_omnisphere_library",
    "scan_serum_presets",
    "scan_native_presets",
    # Indexing (2)
    "index_presets_to_catalog",
    "index_stats",
    # Search (6)
    "search_sound",
    "search_sound_by_character",
    "search_similar",
    "search_for_genre",
    "get_plugin_affinity",
    "get_best_plugin_for",
    # Analysis (3)
    "analyze_sound_character",
    "describe_sound_from_audio",
    "match_sound_from_reference",
    # Description (1)
    "generate_preset_description",
    # Utilities (2)
    "catalog_count",
    "catalog_get_preset",
]


class TestCatalogToolsRegistered:
    """All 18 Sound Catalog tools must be registered."""

    def test_tool_count(self):
        tools = catalog_mcp._tool_manager._tools
        assert len(tools) == 18, f"Expected 18 tools, got {len(tools)}: {sorted(tools.keys())}"

    def test_all_tools_present(self):
        tools = catalog_mcp._tool_manager._tools
        for name in EXPECTED_TOOLS:
            assert name in tools, f"Missing tool: {name}"

    def test_scan_tools_present(self):
        """All 4 scan tools must exist."""
        tools = catalog_mcp._tool_manager._tools
        scan_tools = [t for t in tools if t.startswith("scan_")]
        assert len(scan_tools) == 4, f"Expected 4 scan tools, got {scan_tools}"

    def test_search_tools_present(self):
        """All 6 search tools must exist."""
        tools = catalog_mcp._tool_manager._tools
        search_names = [
            "search_sound", "search_sound_by_character", "search_similar",
            "search_for_genre", "get_plugin_affinity", "get_best_plugin_for",
        ]
        for name in search_names:
            assert name in tools, f"Missing search tool: {name}"


class TestUnifiedServerTotalTools:
    """Unified server must have >= 155 tools."""

    def test_total_tools(self):
        from src.server import mcp as unified_mcp

        tools = unified_mcp._tool_manager._tools
        assert len(tools) >= 155, f"Expected >= 155 tools, got {len(tools)}"

    def test_catalog_tools_in_unified(self):
        from src.server import mcp as unified_mcp

        tools = unified_mcp._tool_manager._tools
        for name in EXPECTED_TOOLS:
            assert name in tools, f"Missing tool in unified server: {name}"


class TestAllCatalogToolsSafe:
    """All catalog tools must use _safe() wrapper — errors return dict, never crash."""

    def test_catalog_count_safe(self):
        """catalog_count should return dict (count or error), never crash."""
        from src.sound_catalog.server import catalog_count

        result = catalog_count()
        assert isinstance(result, dict)

    def test_generate_description_safe(self):
        """generate_preset_description should work with minimal input."""
        from src.sound_catalog.server import generate_preset_description

        result = generate_preset_description(name="Test Preset")
        assert isinstance(result, str)
        assert "Test Preset" in result

    def test_catalog_get_preset_nonexistent(self):
        """Getting nonexistent preset should return error dict, not crash."""
        from src.sound_catalog.server import catalog_get_preset

        result = catalog_get_preset(preset_id="nonexistent__fakeid_12345")
        assert isinstance(result, dict)
        # Should be error or empty — not a crash
        assert "error" in result or "id" in result

    def test_search_sound_safe(self):
        """search_sound should handle errors gracefully."""
        from src.sound_catalog.server import search_sound

        result = search_sound(query="test warm bass")
        # Should return list or error dict, never crash
        assert isinstance(result, (list, dict))

    def test_analyze_sound_character_safe(self):
        """analyze_sound_character with empty samples should not crash."""
        from src.sound_catalog.server import analyze_sound_character

        result = analyze_sound_character(audio_json={"samples": []})
        assert isinstance(result, dict)

    def test_describe_sound_safe(self):
        """describe_sound_from_audio with valid input should not crash."""
        from src.sound_catalog.server import describe_sound_from_audio

        result = describe_sound_from_audio(character={
            "brightness": 0.5, "warmth": 0.5, "attack_speed": 0.5,
            "energy": 0.5, "harmonic_richness": 0.5,
        })
        assert isinstance(result, str)
