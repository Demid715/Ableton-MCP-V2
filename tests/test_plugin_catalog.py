"""Tests for plugin catalog CRUD operations and auto-categorization."""

import os
import tempfile

from src.plugin_intelligence.catalog import (
    PluginCatalog,
    _guess_category,
    _guess_vendor,
)


def _make_catalog() -> tuple[PluginCatalog, str]:
    """Create a temporary catalog and return (catalog, db_path)."""
    tmp = tempfile.mkdtemp()
    db_path = os.path.join(tmp, "test_catalog.db")
    return PluginCatalog(db_path=db_path), db_path


SAMPLE_PLUGINS = [
    {"name": "Serum", "path": "E:/Music/Serum.dll", "format": "vst2", "size_mb": 5.0},
    {"name": "FabFilter Pro-Q 3", "path": "E:/Music/FabFilter Pro-Q 3.vst3", "format": "vst3", "size_mb": 4.0},
    {"name": "Vital", "path": "E:/Music/Vital.dll", "format": "vst2", "size_mb": 3.0},
    {"name": "ValhallaVintageVerb", "path": "E:/Music/ValhallaVintageVerb.vst3", "format": "vst3", "size_mb": 2.0},
    {"name": "Diva", "path": "E:/Music/Diva.dll", "format": "vst2", "size_mb": 6.0},
    {"name": "Omnisphere", "path": "E:/Music/Omnisphere.dll", "format": "vst2", "size_mb": 10.0},
    {"name": "Pro-C 2", "path": "E:/Music/Pro-C 2.vst3", "format": "vst3", "size_mb": 3.5},
    {"name": "Decapitator", "path": "E:/Music/Decapitator.dll", "format": "vst2", "size_mb": 1.5},
    {"name": "RC-20 Retro Color", "path": "E:/Music/RC-20.dll", "format": "vst2", "size_mb": 2.5},
    {"name": "XO", "path": "E:/Music/XO.dll", "format": "vst2", "size_mb": 1.0},
]


# --- add_plugin ---


def test_add_plugin_returns_id():
    catalog, _ = _make_catalog()
    pid = catalog.add_plugin(SAMPLE_PLUGINS[0])
    assert isinstance(pid, int)
    assert pid > 0
    catalog.close()


def test_add_plugin_stores_data():
    catalog, _ = _make_catalog()
    pid = catalog.add_plugin(SAMPLE_PLUGINS[0])
    info = catalog.get_plugin_info(pid)
    assert info is not None
    assert info["name"] == "Serum"
    assert info["path"] == "E:/Music/Serum.dll"
    assert info["format"] == "vst2"
    catalog.close()


def test_add_plugin_auto_categorizes():
    catalog, _ = _make_catalog()
    pid = catalog.add_plugin({"name": "Serum", "path": "/p/Serum.dll", "format": "vst2"})
    info = catalog.get_plugin_info(pid)
    assert info["category"] == "instrument"
    assert info["subcategory"] == "synth"
    assert info["vendor"] == "Xfer Records"
    catalog.close()


def test_add_plugin_respects_explicit_category():
    catalog, _ = _make_catalog()
    pid = catalog.add_plugin({
        "name": "Serum",
        "path": "/p/Serum.dll",
        "format": "vst2",
        "category": "custom_cat",
        "subcategory": "custom_sub",
        "vendor": "Custom Vendor",
    })
    info = catalog.get_plugin_info(pid)
    assert info["category"] == "custom_cat"
    assert info["subcategory"] == "custom_sub"
    assert info["vendor"] == "Custom Vendor"
    catalog.close()


def test_add_plugin_upsert_on_same_path():
    catalog, _ = _make_catalog()
    catalog.add_plugin({"name": "Serum", "path": "/p/Serum.dll", "format": "vst2"})
    catalog.add_plugin({"name": "Serum v2", "path": "/p/Serum.dll", "format": "vst2"})
    # Should have replaced, not duplicated
    all_plugins = catalog.list_all_plugins()
    assert len(all_plugins) == 1
    assert all_plugins[0]["name"] == "Serum v2"
    catalog.close()


# --- add_plugins_batch ---


def test_add_plugins_batch():
    catalog, _ = _make_catalog()
    count = catalog.add_plugins_batch(SAMPLE_PLUGINS)
    assert count == 10
    assert len(catalog.list_all_plugins()) == 10
    catalog.close()


# --- find_plugin ---


def test_find_plugin_by_name():
    catalog, _ = _make_catalog()
    catalog.add_plugins_batch(SAMPLE_PLUGINS)
    results = catalog.find_plugin("Serum")
    assert len(results) == 1
    assert results[0]["name"] == "Serum"
    catalog.close()


def test_find_plugin_partial_match():
    catalog, _ = _make_catalog()
    catalog.add_plugins_batch(SAMPLE_PLUGINS)
    results = catalog.find_plugin("Pro")
    names = {r["name"] for r in results}
    assert "FabFilter Pro-Q 3" in names
    assert "Pro-C 2" in names
    catalog.close()


def test_find_plugin_case_insensitive():
    catalog, _ = _make_catalog()
    catalog.add_plugins_batch(SAMPLE_PLUGINS)
    results = catalog.find_plugin("serum")
    assert len(results) == 1
    catalog.close()


def test_find_plugin_no_match():
    catalog, _ = _make_catalog()
    catalog.add_plugins_batch(SAMPLE_PLUGINS)
    results = catalog.find_plugin("NonExistent")
    assert results == []
    catalog.close()


# --- find_by_category ---


def test_find_by_category_instrument():
    catalog, _ = _make_catalog()
    catalog.add_plugins_batch(SAMPLE_PLUGINS)
    instruments = catalog.find_by_category("instrument")
    names = {r["name"] for r in instruments}
    assert "Serum" in names
    assert "Vital" in names
    assert "Diva" in names
    assert "Omnisphere" in names
    assert "XO" in names
    catalog.close()


def test_find_by_category_effect():
    catalog, _ = _make_catalog()
    catalog.add_plugins_batch(SAMPLE_PLUGINS)
    effects = catalog.find_by_category("effect")
    names = {r["name"] for r in effects}
    assert "FabFilter Pro-Q 3" in names
    assert "ValhallaVintageVerb" in names
    assert "Pro-C 2" in names
    assert "Decapitator" in names
    catalog.close()


# --- find_instrument / find_effect ---


def test_find_instrument():
    catalog, _ = _make_catalog()
    catalog.add_plugins_batch(SAMPLE_PLUGINS)
    instruments = catalog.find_instrument()
    assert all(r["category"] == "instrument" for r in instruments)
    assert len(instruments) >= 4
    catalog.close()


def test_find_effect():
    catalog, _ = _make_catalog()
    catalog.add_plugins_batch(SAMPLE_PLUGINS)
    effects = catalog.find_effect()
    assert all(r["category"] == "effect" for r in effects)
    assert len(effects) >= 4
    catalog.close()


# --- find_by_subcategory ---


def test_find_by_subcategory():
    catalog, _ = _make_catalog()
    catalog.add_plugins_batch(SAMPLE_PLUGINS)
    synths = catalog.find_by_subcategory("synth")
    names = {r["name"] for r in synths}
    assert "Serum" in names
    assert "Vital" in names
    catalog.close()


# --- find_by_vendor ---


def test_find_by_vendor():
    catalog, _ = _make_catalog()
    catalog.add_plugins_batch(SAMPLE_PLUGINS)
    fabfilter = catalog.find_by_vendor("FabFilter")
    assert len(fabfilter) >= 2
    catalog.close()


def test_find_by_vendor_partial():
    catalog, _ = _make_catalog()
    catalog.add_plugins_batch(SAMPLE_PLUGINS)
    results = catalog.find_by_vendor("Valhalla")
    assert len(results) >= 1
    catalog.close()


# --- get_plugin_info ---


def test_get_plugin_info_exists():
    catalog, _ = _make_catalog()
    pid = catalog.add_plugin(SAMPLE_PLUGINS[0])
    info = catalog.get_plugin_info(pid)
    assert info is not None
    assert info["id"] == pid
    catalog.close()


def test_get_plugin_info_not_found():
    catalog, _ = _make_catalog()
    info = catalog.get_plugin_info(9999)
    assert info is None
    catalog.close()


# --- categorize_plugin ---


def test_categorize_plugin():
    catalog, _ = _make_catalog()
    pid = catalog.add_plugin({"name": "Unknown", "path": "/p/u.dll", "format": "vst2"})
    result = catalog.categorize_plugin(pid, "effect", "compressor")
    assert result is True
    info = catalog.get_plugin_info(pid)
    assert info["category"] == "effect"
    assert info["subcategory"] == "compressor"
    catalog.close()


def test_categorize_plugin_not_found():
    catalog, _ = _make_catalog()
    result = catalog.categorize_plugin(9999, "effect")
    assert result is False
    catalog.close()


# --- set_vendor ---


def test_set_vendor():
    catalog, _ = _make_catalog()
    pid = catalog.add_plugin({"name": "Unknown", "path": "/p/u.dll", "format": "vst2"})
    result = catalog.set_vendor(pid, "My Vendor")
    assert result is True
    info = catalog.get_plugin_info(pid)
    assert info["vendor"] == "My Vendor"
    catalog.close()


# --- delete_plugin ---


def test_delete_plugin():
    catalog, _ = _make_catalog()
    pid = catalog.add_plugin(SAMPLE_PLUGINS[0])
    result = catalog.delete_plugin(pid)
    assert result is True
    assert catalog.get_plugin_info(pid) is None
    catalog.close()


def test_delete_plugin_not_found():
    catalog, _ = _make_catalog()
    result = catalog.delete_plugin(9999)
    assert result is False
    catalog.close()


# --- count ---


def test_count():
    catalog, _ = _make_catalog()
    catalog.add_plugins_batch(SAMPLE_PLUGINS)
    stats = catalog.count()
    assert stats["total"] == 10
    assert stats["instruments"] >= 4
    assert stats["effects"] >= 4
    catalog.close()


def test_count_empty():
    catalog, _ = _make_catalog()
    stats = catalog.count()
    assert stats["total"] == 0
    assert stats["instruments"] == 0
    assert stats["effects"] == 0
    assert stats["uncategorized"] == 0
    catalog.close()


# --- import_from_scanner ---


def test_import_from_scanner():
    catalog, _ = _make_catalog()
    scanner_results = [
        {"name": "Serum", "path": "E:/Serum.dll", "format": "vst2", "size_mb": 5.0, "modified_at": "2025-01-01"},
        {"name": "Pro-Q 3", "path": "E:/ProQ3.vst3", "format": "vst3", "size_mb": 4.0, "modified_at": "2025-01-02"},
    ]
    count = catalog.import_from_scanner(scanner_results)
    assert count == 2
    all_p = catalog.list_all_plugins()
    assert len(all_p) == 2
    catalog.close()


# --- list_all_plugins ordering ---


def test_list_all_ordered_by_name():
    catalog, _ = _make_catalog()
    catalog.add_plugins_batch(SAMPLE_PLUGINS)
    all_p = catalog.list_all_plugins()
    names = [p["name"] for p in all_p]
    assert names == sorted(names)
    catalog.close()


# --- persistence ---


def test_persistence_across_instances():
    tmp = tempfile.mkdtemp()
    db_path = os.path.join(tmp, "persist.db")

    cat1 = PluginCatalog(db_path=db_path)
    cat1.add_plugins_batch(SAMPLE_PLUGINS)
    cat1.close()

    cat2 = PluginCatalog(db_path=db_path)
    assert len(cat2.list_all_plugins()) == 10
    cat2.close()


# --- auto-categorization helpers ---


def test_guess_vendor_serum():
    assert _guess_vendor("Serum") == "Xfer Records"


def test_guess_vendor_fabfilter():
    assert _guess_vendor("FabFilter Pro-Q 3") == "FabFilter"


def test_guess_vendor_unknown():
    assert _guess_vendor("SomeRandomPlugin") == ""


def test_guess_category_serum():
    cat, sub = _guess_category("Serum")
    assert cat == "instrument"
    assert sub == "synth"


def test_guess_category_pro_q():
    cat, sub = _guess_category("Pro-Q 3")
    assert cat == "effect"
    assert sub == "eq"


def test_guess_category_unknown():
    cat, sub = _guess_category("SomeRandomPlugin")
    assert cat == ""
    assert sub == ""
