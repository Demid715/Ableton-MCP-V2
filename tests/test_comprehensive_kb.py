"""Comprehensive tests for KnowledgeBaseReader."""

import pytest

from src.plugin_intelligence.kb_reader import KnowledgeBaseReader


@pytest.fixture(scope="module")
def kb():
    """Shared KB reader instance (reads once for all tests)."""
    return KnowledgeBaseReader()


# --- Initialization ---

class TestKBInit:
    def test_creates_instance(self, kb):
        assert kb is not None

    def test_list_all_plugins_not_empty(self, kb):
        plugins = kb.list_all_plugins()
        assert len(plugins) > 0

    def test_list_categories_not_empty(self, kb):
        cats = kb.list_categories()
        assert len(cats) > 0


# --- Plugin Count ---

class TestPluginCount:
    def test_at_least_400_plugins(self, kb):
        plugins = kb.list_all_plugins()
        assert len(plugins) >= 400, f"Expected 400+ plugins, got {len(plugins)}"

    def test_at_least_15_categories(self, kb):
        cats = kb.list_categories()
        assert len(cats) >= 15


# --- get_plugin_info ---

class TestGetPluginInfo:
    @pytest.mark.parametrize("plugin_name", [
        "FabFilter Pro-Q 3", "FabFilter Pro-C 2", "FabFilter Pro-L 2",
        "ValhallaVintageVerb", "Soundtoys Decapitator", "Serum",
        "iZotope Trash 2", "Antares Auto-Tune EFX+",
    ])
    def test_known_plugins_found(self, kb, plugin_name):
        info = kb.get_plugin_info(plugin_name)
        assert info is not None, f"Plugin {plugin_name} not found in KB"

    def test_unknown_plugin_returns_none(self, kb):
        info = kb.get_plugin_info("NonExistentPlugin12345")
        assert info is None

    def test_plugin_info_has_name(self, kb):
        info = kb.get_plugin_info("FabFilter Pro-Q 3")
        assert info is not None
        assert "name" in info

    def test_plugin_info_has_content(self, kb):
        info = kb.get_plugin_info("FabFilter Pro-Q 3")
        assert info is not None
        assert len(info.get("content", "")) > 0 or len(info.get("name", "")) > 0

    def test_fuzzy_match(self, kb):
        # Should find via fuzzy matching
        info = kb.get_plugin_info("Pro-Q 3")
        assert info is not None

    def test_case_insensitive(self, kb):
        info = kb.get_plugin_info("fabfilter pro-q 3")
        assert info is not None


# --- search_plugins_for_role ---

class TestSearchPluginsForRole:
    @pytest.mark.parametrize("role", [
        "eq", "compressor", "reverb", "delay", "saturation",
        "limiter", "de-esser",
    ])
    def test_common_roles_return_results(self, kb, role):
        results = kb.search_plugins_for_role(role)
        assert len(results) > 0, f"No plugins found for role: {role}"

    def test_results_are_list_of_dicts(self, kb):
        results = kb.search_plugins_for_role("eq")
        assert isinstance(results, list)
        if len(results) > 0:
            assert isinstance(results[0], dict)

    def test_unknown_role_empty(self, kb):
        results = kb.search_plugins_for_role("quantum_processor_9000")
        assert len(results) == 0


# --- get_genre_settings ---

class TestGetGenreSettings:
    def test_returns_dict_or_none(self, kb):
        result = kb.get_genre_settings("FabFilter Pro-Q 3", "dark_rnb")
        assert result is None or isinstance(result, dict)

    def test_unknown_plugin_returns_none(self, kb):
        result = kb.get_genre_settings("NonExistentPlugin", "dark_rnb")
        assert result is None

    def test_unknown_genre(self, kb):
        result = kb.get_genre_settings("FabFilter Pro-Q 3", "alien_music")
        assert result is None or isinstance(result, dict)


# --- list_all_plugins ---

class TestListAllPlugins:
    def test_returns_list_of_strings(self, kb):
        plugins = kb.list_all_plugins()
        assert isinstance(plugins, list)
        for p in plugins[:10]:
            assert isinstance(p, str)

    def test_no_duplicates(self, kb):
        plugins = kb.list_all_plugins()
        # Allow some case-insensitive duplicates but check for exact dupes
        assert len(plugins) == len(set(plugins))

    def test_known_plugins_in_list(self, kb):
        plugins = kb.list_all_plugins()
        plugin_lower = [p.lower() for p in plugins]
        # At least some well-known plugins should be present
        found_any = any(
            any(k in p for p in plugin_lower)
            for k in ["pro-q", "pro-c", "serum", "ozone"]
        )
        assert found_any, "No known plugins found in KB list"


# --- list_categories ---

class TestListCategories:
    def test_returns_list_of_strings(self, kb):
        cats = kb.list_categories()
        assert isinstance(cats, list)
        for c in cats:
            assert isinstance(c, str)

    def test_has_common_categories(self, kb):
        cats_lower = [c.lower() for c in kb.list_categories()]
        # At least some common categories should exist
        found = sum(1 for c in cats_lower if any(
            k in c for k in ["eq", "comp", "reverb", "delay", "synth", "saturation"]
        ))
        assert found >= 3, f"Expected common categories, got: {cats_lower}"


# --- Edge cases ---

class TestEdgeCases:
    def test_empty_string_search(self, kb):
        results = kb.search_plugins_for_role("")
        assert isinstance(results, list)

    def test_special_characters_in_name(self, kb):
        info = kb.get_plugin_info("@#$%^&*()")
        assert info is None

    def test_very_long_string(self, kb):
        info = kb.get_plugin_info("x" * 1000)
        assert info is None
