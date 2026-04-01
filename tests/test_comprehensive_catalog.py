"""Comprehensive tests for plugin catalog."""

import os
import tempfile

import pytest

from src.plugin_intelligence.catalog import CATEGORY_MAP, VENDOR_MAP, PluginCatalog


@pytest.fixture
def catalog():
    """Create a temporary catalog with test data."""
    with tempfile.TemporaryDirectory() as tmp:
        db_path = os.path.join(tmp, "test.db")
        cat = PluginCatalog(db_path=db_path)

        # Import test plugins
        _d = "2026-01-01"
        test_plugins = [
            {"name": "TestEQ", "path": "/test/eq.dll", "format": "vst2", "size_mb": 1.0, "modified_at": _d},
            {"name": "TestComp", "path": "/test/comp.dll", "format": "vst2", "size_mb": 2.0, "modified_at": _d},
            {"name": "TestSynth", "path": "/test/synth.dll", "format": "vst3", "size_mb": 5.0, "modified_at": _d},
            {"name": "FabFilter Pro-Q 3", "path": "/test/proq3.dll",
             "format": "vst3", "size_mb": 4.0, "modified_at": _d},
            {"name": "Serum_x64", "path": "/test/serum.dll", "format": "vst2", "size_mb": 10.0, "modified_at": _d},
        ]
        cat.import_from_scanner(test_plugins)
        yield cat
        cat.close()


# --- VENDOR_MAP ---

class TestVendorMap:
    def test_not_empty(self):
        assert len(VENDOR_MAP) > 0

    def test_has_fabfilter(self):
        found = any("fabfilter" in k.lower() or "fabfilter" in v.lower() for k, v in VENDOR_MAP.items())
        assert found

    def test_values_are_strings(self):
        for k, v in VENDOR_MAP.items():
            assert isinstance(k, str)
            assert isinstance(v, str)


# --- CATEGORY_MAP ---

class TestCategoryMap:
    def test_not_empty(self):
        assert len(CATEGORY_MAP) > 0

    def test_values_are_tuples(self):
        for k, v in CATEGORY_MAP.items():
            assert isinstance(v, tuple)
            assert len(v) == 2

    def test_has_common_categories(self):
        categories = set(v[0] for v in CATEGORY_MAP.values())
        assert "instrument" in categories or "effect" in categories


# --- PluginCatalog basic ---

class TestCatalogBasic:
    def test_list_all_plugins(self, catalog):
        plugins = catalog.list_all_plugins()
        assert isinstance(plugins, list)
        assert len(plugins) == 5

    def test_find_plugin(self, catalog):
        results = catalog.find_plugin("FabFilter Pro-Q 3")
        assert len(results) >= 1
        assert results[0]["name"] == "FabFilter Pro-Q 3"

    def test_find_plugin_not_found(self, catalog):
        results = catalog.find_plugin("NonExistent12345")
        assert len(results) == 0

    def test_find_plugin_partial(self, catalog):
        results = catalog.find_plugin("Pro-Q")
        assert len(results) >= 1

    def test_find_instrument(self, catalog):
        instruments = catalog.find_instrument()
        assert isinstance(instruments, list)

    def test_find_effect(self, catalog):
        effects = catalog.find_effect()
        assert isinstance(effects, list)

    def test_get_plugin_info_by_id(self, catalog):
        plugins = catalog.list_all_plugins()
        if plugins and "id" in plugins[0]:
            info = catalog.get_plugin_info(plugins[0]["id"])
            assert info is not None


# --- Import and search ---

class TestCatalogImportSearch:
    def test_import_adds_plugins(self):
        with tempfile.TemporaryDirectory() as tmp:
            cat = PluginCatalog(db_path=os.path.join(tmp, "test.db"))
            cat.import_from_scanner([
                {"name": "PlugA", "path": "/a.dll", "format": "vst2", "size_mb": 1.0, "modified_at": ""},
            ])
            assert len(cat.list_all_plugins()) >= 1
            cat.close()

    def test_import_empty_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            cat = PluginCatalog(db_path=os.path.join(tmp, "test.db"))
            cat.import_from_scanner([])
            assert len(cat.list_all_plugins()) == 0
            cat.close()

    def test_find_by_vendor(self, catalog):
        results = catalog.find_by_vendor("FabFilter")
        assert isinstance(results, list)

    def test_find_by_category(self, catalog):
        results = catalog.find_by_category("effect")
        assert isinstance(results, list)

    def test_find_by_subcategory(self, catalog):
        results = catalog.find_by_subcategory("eq")
        assert isinstance(results, list)


# --- categorize_plugin ---

class TestCategorizePlugin:
    def test_categorize(self):
        with tempfile.TemporaryDirectory() as tmp:
            cat = PluginCatalog(db_path=os.path.join(tmp, "test.db"))
            cat.import_from_scanner([
                {"name": "TestPlugin", "path": "/my.dll", "format": "vst2", "size_mb": 1.0, "modified_at": ""},
            ])
            plugins = cat.list_all_plugins()
            if plugins and "id" in plugins[0]:
                result = cat.categorize_plugin(plugins[0]["id"], "effect", "eq")
                assert isinstance(result, bool)
            cat.close()
