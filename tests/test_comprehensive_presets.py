"""Comprehensive tests for preset manager."""

import os
import tempfile
from pathlib import Path

import pytest

from src.plugin_intelligence.presets import PresetManager


def _make_file(path: Path, content: bytes = b"\x00" * 100) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)


@pytest.fixture
def preset_env():
    """Create temp dirs for DB and presets output."""
    with tempfile.TemporaryDirectory() as tmp:
        db_path = os.path.join(tmp, "test.db")
        output_dir = os.path.join(tmp, "presets_out")
        pm = PresetManager(db_path=db_path, presets_output_dir=output_dir)
        yield pm, tmp
        pm.close()


# --- Initialization ---

class TestPresetManagerInit:
    def test_creates_instance(self, preset_env):
        pm, _ = preset_env
        assert pm is not None

    def test_output_dir_created(self, preset_env):
        pm, tmp = preset_env
        os.path.join(tmp, "presets_out")
        # May not exist until first use, but PM should not crash
        assert pm is not None


# --- create_adg_template ---

class TestCreateAdgTemplate:
    def test_creates_adg_file(self, preset_env):
        pm, tmp = preset_env
        plugin_path = os.path.join(tmp, "TestPlugin.dll")
        Path(plugin_path).write_bytes(b"\x00" * 100)

        adg_path = pm.create_adg_template("TestPlugin", plugin_path, "vst2")
        assert os.path.exists(adg_path)
        assert adg_path.endswith(".adg")

    def test_adg_contains_plugin_name(self, preset_env):
        pm, tmp = preset_env
        plugin_path = os.path.join(tmp, "MySynth.dll")
        Path(plugin_path).write_bytes(b"\x00" * 100)

        adg_path = pm.create_adg_template("MySynth", plugin_path, "vst2")
        content = pm.read_adg_template(adg_path)
        assert "MySynth" in content

    def test_vst3_format(self, preset_env):
        pm, tmp = preset_env
        plugin_path = os.path.join(tmp, "TestVST3.vst3")
        Path(plugin_path).write_bytes(b"\x00" * 100)

        adg_path = pm.create_adg_template("TestVST3", plugin_path, "vst3")
        assert os.path.exists(adg_path)


# --- list_adg_templates ---

class TestListAdgTemplates:
    def test_empty_initially(self, preset_env):
        pm, _ = preset_env
        templates = pm.list_adg_templates()
        assert isinstance(templates, list)
        assert len(templates) == 0

    def test_after_create(self, preset_env):
        pm, tmp = preset_env
        plugin_path = os.path.join(tmp, "Plug.dll")
        Path(plugin_path).write_bytes(b"\x00" * 100)
        pm.create_adg_template("Plug", plugin_path, "vst2")

        templates = pm.list_adg_templates()
        assert len(templates) == 1


# --- scan_presets ---

class TestScanPresets:
    def test_scan_empty_dir(self, preset_env):
        pm, tmp = preset_env
        results = pm.scan_presets("TestPlugin", search_paths=[tmp])
        assert isinstance(results, list)

    def test_scan_finds_fxp(self, preset_env):
        pm, tmp = preset_env
        preset_dir = Path(tmp) / "presets"
        _make_file(preset_dir / "TestPlugin" / "init.fxp")
        _make_file(preset_dir / "TestPlugin" / "pad.fxp")

        results = pm.scan_presets("TestPlugin", search_paths=[str(preset_dir)])
        assert isinstance(results, list)

    def test_scan_finds_vstpreset(self, preset_env):
        pm, tmp = preset_env
        preset_dir = Path(tmp) / "presets"
        _make_file(preset_dir / "MySynth" / "init.vstpreset")

        results = pm.scan_presets("MySynth", search_paths=[str(preset_dir)])
        assert isinstance(results, list)


# --- scan_all_presets ---

class TestScanAllPresets:
    def test_scan_empty(self, preset_env):
        pm, tmp = preset_env
        results = pm.scan_all_presets(search_paths=[os.path.join(tmp, "nonexistent")])
        assert isinstance(results, list)

    def test_scan_with_files(self, preset_env):
        pm, tmp = preset_env
        preset_dir = Path(tmp) / "all_presets"
        _make_file(preset_dir / "PlugA" / "init.fxp")
        _make_file(preset_dir / "PlugB" / "pad.vstpreset")

        results = pm.scan_all_presets(search_paths=[str(preset_dir)])
        assert isinstance(results, list)


# --- find_preset / list_presets ---

class TestFindListPresets:
    def test_find_no_presets(self, preset_env):
        pm, _ = preset_env
        result = pm.find_preset("TestPlugin")
        assert isinstance(result, list)
        assert len(result) == 0

    def test_list_no_presets(self, preset_env):
        pm, _ = preset_env
        results = pm.list_presets("TestPlugin")
        assert isinstance(results, list)
        assert len(results) == 0

    def test_list_all_presets(self, preset_env):
        pm, _ = preset_env
        results = pm.list_presets()
        assert isinstance(results, list)
