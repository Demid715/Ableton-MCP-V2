"""Tests for Knowledge Base reader — KB markdown parsing and search."""

from pathlib import Path

from src.plugin_intelligence.kb_reader import KnowledgeBaseReader, _normalize_name

# --- KB path resolution ---

_KB_PATH = Path(__file__).resolve().parents[2] / "knowledge" / "07-plugin-reference"


def _make_reader() -> KnowledgeBaseReader:
    return KnowledgeBaseReader(kb_path=_KB_PATH)


# --- _normalize_name ---


def test_normalize_strips_vendor():
    assert _normalize_name("FabFilter Pro-Q 3") == "proq3"


def test_normalize_strips_vendor_soundtoys():
    assert _normalize_name("Soundtoys Decapitator") == "decapitator"


def test_normalize_case_insensitive():
    assert _normalize_name("PRO-C 2") == _normalize_name("pro-c 2")


def test_normalize_collapses_spaces_hyphens():
    assert _normalize_name("Pro - Q  3") == "proq3"


# --- Loading ---


def test_loads_plugins():
    kb = _make_reader()
    assert kb.count() > 100, f"Expected >100 plugins, got {kb.count()}"


def test_list_categories():
    kb = _make_reader()
    cats = kb.list_categories()
    assert len(cats) >= 10
    assert "compressors_limiters" in cats or "eq" in cats


def test_list_all_plugins():
    kb = _make_reader()
    names = kb.list_all_plugins()
    assert len(names) > 100


# --- get_plugin_info ---


def test_get_plugin_info_exact():
    kb = _make_reader()
    info = kb.get_plugin_info("FabFilter Pro-C 2 (8 стилей компрессии)")
    assert info is not None
    assert "pro-c" in info["name"].lower() or "Pro-C" in info["name"]


def test_get_plugin_info_fuzzy():
    """Pro-Q 3 should match FabFilter Pro-Q 3."""
    kb = _make_reader()
    info = kb.get_plugin_info("Pro-Q 3")
    assert info is not None
    assert "pro-q" in info["name"].lower()


def test_get_plugin_info_substring():
    """Substring match should work."""
    kb = _make_reader()
    info = kb.get_plugin_info("Decapitator")
    assert info is not None


def test_get_plugin_info_not_found():
    kb = _make_reader()
    info = kb.get_plugin_info("NonExistentPlugin12345")
    assert info is None


def test_plugin_has_sound_character():
    kb = _make_reader()
    info = kb.get_plugin_info("Pro-Q 3")
    assert info is not None
    assert info["sound_character"], "sound_character should not be empty"


def test_plugin_has_best_use():
    kb = _make_reader()
    info = kb.get_plugin_info("Pro-C 2")
    assert info is not None
    assert info["best_use"], "best_use should not be empty"


def test_plugin_has_category():
    kb = _make_reader()
    info = kb.get_plugin_info("Pro-C 2")
    assert info is not None
    assert info["category"] == "compressors_limiters"


# --- search_plugins_for_role ---


def test_search_eq_plugins():
    kb = _make_reader()
    results = kb.search_plugins_for_role("eq")
    assert len(results) > 5, f"Expected >5 EQ plugins, got {len(results)}"


def test_search_compressor_plugins():
    kb = _make_reader()
    results = kb.search_plugins_for_role("compressor")
    assert len(results) > 5


def test_search_reverb_plugins():
    kb = _make_reader()
    results = kb.search_plugins_for_role("reverb")
    assert len(results) > 3


def test_search_with_genre_filter():
    kb = _make_reader()
    all_comps = kb.search_plugins_for_role("compressor")
    rnb_comps = kb.search_plugins_for_role("compressor", genre="R&B")
    # Genre-filtered should be <= all
    assert len(rnb_comps) <= len(all_comps)
    # Should still find some
    assert len(rnb_comps) > 0


def test_search_unknown_role():
    kb = _make_reader()
    results = kb.search_plugins_for_role("zzz_nonexistent_role_zzz")
    assert results == []


# --- get_genre_settings ---


def test_genre_settings_found():
    """H3000 Factory has R&B genre tricks."""
    kb = _make_reader()
    settings = kb.get_genre_settings("H3000 Factory", "rnb")
    assert settings is not None
    assert "tip" in settings


def test_genre_settings_not_found():
    kb = _make_reader()
    settings = kb.get_genre_settings("Pro-Q 3", "zzz_nonexistent_genre")
    # Pro-Q 3 may not have genre tricks at all
    assert settings is None


def test_genre_settings_unknown_plugin():
    kb = _make_reader()
    settings = kb.get_genre_settings("NonExistent12345", "trap")
    assert settings is None


# --- Caching ---


def test_caching_does_not_reload():
    """Second access should use cache (same count, no reload)."""
    kb = _make_reader()
    count1 = kb.count()
    count2 = kb.count()
    assert count1 == count2
    assert kb._loaded is True


# --- Genre tricks parsing ---


def test_genre_tricks_parsed():
    """Plugins with Genre Tricks should have non-empty genre_tricks dict."""
    kb = _make_reader()
    # H3000 Factory has R&B, Trap, Pop tricks
    info = kb.get_plugin_info("H3000 Factory")
    assert info is not None
    tricks = info.get("genre_tricks", {})
    assert len(tricks) > 0, f"Expected genre tricks for H3000 Factory, got {tricks}"
