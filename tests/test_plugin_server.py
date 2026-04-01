"""Tests for Plugin Intelligence MCP Server — tool registration and structure."""

from src.plugin_intelligence.server import mcp

# --- Tool registration ---


def test_tools_registered():
    tools = mcp._tool_manager._tools
    assert len(tools) >= 30


def test_scanner_tools_exist():
    tools = set(mcp._tool_manager._tools.keys())
    expected = {
        "scan_vst2", "scan_vst3", "scan_ableton_packs",
        "scan_all_plugins", "get_cached_plugins", "get_cached_presets",
    }
    assert expected.issubset(tools)


def test_catalog_tools_exist():
    tools = set(mcp._tool_manager._tools.keys())
    expected = {
        "list_all_plugins", "find_plugin", "find_by_category",
        "find_by_subcategory", "find_by_vendor", "find_instruments",
        "find_effects", "get_plugin_info", "categorize_plugin",
        "set_plugin_vendor", "plugin_stats",
    }
    assert expected.issubset(tools)


def test_preset_tools_exist():
    tools = set(mcp._tool_manager._tools.keys())
    expected = {
        "scan_presets", "scan_all_presets", "find_preset",
        "list_presets", "create_adg_template", "list_adg_templates",
        "preset_stats",
    }
    assert expected.issubset(tools)


def test_template_tools_exist():
    tools = set(mcp._tool_manager._tools.keys())
    expected = {
        "get_mixing_template", "get_mastering_chain",
        "get_genre_template", "get_full_session_plan",
        "list_track_types", "list_genres",
    }
    assert expected.issubset(tools)


def test_recommender_tools_exist():
    tools = set(mcp._tool_manager._tools.keys())
    expected = {
        "suggest_chain", "suggest_fix", "suggest_sidechain",
    }
    assert expected.issubset(tools)


# --- All tools have descriptions ---


def test_all_tools_have_descriptions():
    for name, tool in mcp._tool_manager._tools.items():
        assert tool.description, f"Tool '{name}' has no description"


# --- Tool count per category ---


def test_scanner_tool_count():
    scanner_tools = [t for t in mcp._tool_manager._tools if t.startswith("scan_") or t.startswith("get_cached")]
    assert len(scanner_tools) >= 5


def test_catalog_tool_count():
    catalog_tools = [
        t for t in mcp._tool_manager._tools
        if t.startswith("find_") or t in ("list_all_plugins", "get_plugin_info", "categorize_plugin",
                                           "set_plugin_vendor", "plugin_stats")
    ]
    assert len(catalog_tools) >= 8


def test_template_tool_count():
    template_tools = [
        t for t in mcp._tool_manager._tools
        if t.startswith("get_mixing") or t.startswith("get_mastering") or t.startswith("get_genre")
        or t.startswith("get_full") or t.startswith("list_track") or t.startswith("list_genre")
    ]
    assert len(template_tools) >= 5


def test_recommender_tool_count():
    rec_tools = [t for t in mcp._tool_manager._tools if t.startswith("suggest_")]
    assert len(rec_tools) >= 3


# --- KB tools ---


def test_kb_tools_exist():
    tools = set(mcp._tool_manager._tools.keys())
    expected = {"get_plugin_details", "suggest_chain_for_genre"}
    assert expected.issubset(tools), f"Missing KB tools: {expected - tools}"


def test_get_plugin_details_has_description():
    tool = mcp._tool_manager._tools.get("get_plugin_details")
    assert tool is not None
    assert tool.description
    assert "Knowledge Base" in tool.description


def test_suggest_chain_for_genre_has_description():
    tool = mcp._tool_manager._tools.get("suggest_chain_for_genre")
    assert tool is not None
    assert tool.description
    assert "genre" in tool.description.lower()


def test_total_tool_count():
    """Should have at least 35 tools (33 original + 2 new KB tools)."""
    tools = mcp._tool_manager._tools
    assert len(tools) >= 35
