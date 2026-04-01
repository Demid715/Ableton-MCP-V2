"""Tests for preset_loader module — mapper, loader, server."""

import json
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.preset_loader.mapper import PresetMapper


# ===========================================================================
# Test data
# ===========================================================================

SAMPLE_MAP = {
    "plugin": "TestSynth",
    "method": "CC0+PC",
    "note": "Test map",
    "folders": {
        "Bass": {
            "cc0": 1,
            "count": 3,
            "presets": {
                "0": "BA Dark Sub",
                "1": "BA Fat Wobble",
                "2": "BA Reese",
            },
        },
        "Pads": {
            "cc0": 2,
            "count": 2,
            "presets": {
                "0": "PD Warm Cloud",
                "1": "PD Dark Atmosphere",
            },
        },
        "Leads": {
            "cc0": 3,
            "count": 2,
            "presets": {
                "0": "LD Screamy",
                "1": "LD Soft Pluck",
            },
        },
    },
}


@pytest.fixture
def map_file(tmp_path: Path) -> Path:
    """Create a temporary preset map JSON file."""
    path = tmp_path / "testsynth_preset_map.json"
    path.write_text(json.dumps(SAMPLE_MAP), encoding="utf-8")
    return path


@pytest.fixture
def mapper(map_file: Path) -> PresetMapper:
    """Create a PresetMapper with test data loaded."""
    m = PresetMapper(map_file)
    return m


# ===========================================================================
# PresetMapper tests
# ===========================================================================


class TestPresetMapper:
    def test_load_map(self, mapper: PresetMapper) -> None:
        assert "TestSynth" in mapper.loaded_plugins

    def test_resolve_exact(self, mapper: PresetMapper) -> None:
        result = mapper.resolve("TestSynth", "BA Dark Sub")
        assert result is not None
        assert result["cc0"] == 1
        assert result["pc"] == 0
        assert result["folder"] == "Bass"

    def test_resolve_case_insensitive(self, mapper: PresetMapper) -> None:
        result = mapper.resolve("testsynth", "ba dark sub")
        assert result is not None
        assert result["cc0"] == 1
        assert result["pc"] == 0

    def test_resolve_contains_match(self, mapper: PresetMapper) -> None:
        result = mapper.resolve("TestSynth", "Dark Sub")
        assert result is not None
        assert result["full_name"] == "BA Dark Sub"

    def test_resolve_not_found(self, mapper: PresetMapper) -> None:
        result = mapper.resolve("TestSynth", "Nonexistent Preset")
        assert result is None

    def test_resolve_wrong_plugin(self, mapper: PresetMapper) -> None:
        result = mapper.resolve("WrongPlugin", "BA Dark Sub")
        assert result is None

    def test_resolve_partial_name(self, mapper: PresetMapper) -> None:
        result = mapper.resolve("TestSynth", "Reese")
        assert result is not None
        assert result["cc0"] == 1
        assert result["pc"] == 2

    def test_list_folders(self, mapper: PresetMapper) -> None:
        folders = mapper.list_folders("TestSynth")
        assert folders is not None
        assert len(folders) == 3
        assert folders[0]["folder"] == "Bass"
        assert folders[0]["cc0"] == 1
        assert folders[0]["count"] == 3

    def test_list_folders_sorted(self, mapper: PresetMapper) -> None:
        folders = mapper.list_folders("TestSynth")
        assert folders is not None
        cc0s = [f["cc0"] for f in folders]
        assert cc0s == [1, 2, 3]

    def test_list_folders_unknown_plugin(self, mapper: PresetMapper) -> None:
        assert mapper.list_folders("Unknown") is None

    def test_list_presets_in_folder(self, mapper: PresetMapper) -> None:
        presets = mapper.list_presets_in_folder("TestSynth", "Bass")
        assert presets is not None
        assert len(presets) == 3
        assert presets[0]["name"] == "BA Dark Sub"
        assert presets[0]["pc"] == 0

    def test_list_presets_unknown_folder(self, mapper: PresetMapper) -> None:
        assert mapper.list_presets_in_folder("TestSynth", "Unknown") is None

    def test_load_all_maps(self, tmp_path: Path) -> None:
        # Create two map files
        for name, plugin in [("a_preset_map.json", "PluginA"), ("b_preset_map.json", "PluginB")]:
            data = {
                "plugin": plugin,
                "method": "CC0+PC",
                "note": "",
                "folders": {
                    "Default": {
                        "cc0": 1,
                        "count": 1,
                        "presets": {"0": "Preset1"},
                    }
                },
            }
            (tmp_path / name).write_text(json.dumps(data), encoding="utf-8")

        m = PresetMapper()
        loaded = m.load_all_maps(tmp_path)
        assert len(loaded) == 2
        assert "PluginA" in loaded
        assert "PluginB" in loaded

    def test_loaded_plugins(self, mapper: PresetMapper) -> None:
        plugins = mapper.loaded_plugins
        assert len(plugins) == 1
        assert plugins[0] == "TestSynth"


# ===========================================================================
# Loader tests
# ===========================================================================


class TestPresetLoader:
    def test_load_by_coordinates(self) -> None:
        from src.preset_loader.loader import load_preset_by_coordinates

        port = MagicMock()
        result = load_preset_by_coordinates(port, cc0=3, pc=5, channel=0)
        assert result["status"] == "ok"
        assert result["cc0"] == 3
        assert result["pc"] == 5
        # Should have sent CC0 and PC
        assert port.send_message.call_count == 2

    def test_load_by_name_found(self, mapper: PresetMapper) -> None:
        from src.preset_loader.loader import load_preset_by_name

        port = MagicMock()
        result = load_preset_by_name(port, mapper, "TestSynth", "BA Dark Sub")
        assert result["status"] == "ok"
        assert result["preset"] == "BA Dark Sub"
        assert result["folder"] == "Bass"

    def test_load_by_name_not_found(self, mapper: PresetMapper) -> None:
        from src.preset_loader.loader import load_preset_by_name

        port = MagicMock()
        result = load_preset_by_name(port, mapper, "TestSynth", "Nonexistent")
        assert "error" in result

    @patch("src.preset_loader.loader.search_sound")
    def test_search_and_load(self, mock_search: MagicMock, mapper: PresetMapper) -> None:
        from src.preset_loader.loader import search_and_load_preset

        mock_search.return_value = [
            {"name": "BA Dark Sub", "plugin": "TestSynth", "score": 0.1},
            {"name": "BA Fat Wobble", "plugin": "TestSynth", "score": 0.2},
        ]

        port = MagicMock()
        result = search_and_load_preset(
            port, mapper, "dark bass", "TestSynth", category="bass",
        )
        assert result["status"] == "ok"
        assert result["loaded_preset"] == "BA Dark Sub"
        assert result["cc0"] == 1
        assert result["pc"] == 0

    @patch("src.preset_loader.loader.search_sound")
    def test_search_and_load_no_results(self, mock_search: MagicMock, mapper: PresetMapper) -> None:
        from src.preset_loader.loader import search_and_load_preset

        mock_search.return_value = []

        port = MagicMock()
        result = search_and_load_preset(
            port, mapper, "nonexistent sound", "TestSynth",
        )
        assert "error" in result

    @patch("src.preset_loader.loader.search_sound")
    def test_search_and_load_no_mappable(self, mock_search: MagicMock, mapper: PresetMapper) -> None:
        from src.preset_loader.loader import search_and_load_preset

        # Return results that don't exist in the preset map
        mock_search.return_value = [
            {"name": "Unknown Preset", "plugin": "TestSynth", "score": 0.1},
        ]

        port = MagicMock()
        result = search_and_load_preset(
            port, mapper, "weird sound", "TestSynth",
        )
        assert "error" in result
        assert "none matched" in result["error"]


# ===========================================================================
# CC Parameter Control tests
# ===========================================================================

SAMPLE_CC_MAP = {
    "plugin": "TestSynth",
    "params": {
        "Filter_Cutoff": {"cc": 39, "position": 45},
        "Filter_Resonance": {"cc": 40, "position": 46},
        "Osc_A_Level": {"cc": 2, "position": 1},
        "Reverb_Mix": {"cc": 59, "position": 81},
    },
    "note": "Test CC map",
    "mmp_file": "Test.mmp",
    "total_params": 4,
}


@pytest.fixture
def cc_map_file(tmp_path: Path) -> Path:
    """Create a temporary CC map JSON file."""
    path = tmp_path / "testsynth_cc_map.json"
    path.write_text(json.dumps(SAMPLE_CC_MAP), encoding="utf-8")
    return path


@pytest.fixture
def cc_map(cc_map_file: Path):
    """Create a CCParamMap with test data loaded."""
    from src.preset_loader.loader import CCParamMap

    m = CCParamMap()
    m.load_map(cc_map_file)
    return m


class TestCCParamMap:
    def test_load_map(self, cc_map) -> None:
        assert "TestSynth" in cc_map.loaded_plugins

    def test_resolve_exact(self, cc_map) -> None:
        result = cc_map.resolve_param("TestSynth", "Filter_Cutoff")
        assert result is not None
        assert result["cc"] == 39
        assert result["position"] == 45
        assert result["param"] == "Filter_Cutoff"

    def test_resolve_case_insensitive(self, cc_map) -> None:
        result = cc_map.resolve_param("testsynth", "filter_cutoff")
        assert result is not None
        assert result["cc"] == 39

    def test_resolve_partial(self, cc_map) -> None:
        result = cc_map.resolve_param("TestSynth", "Cutoff")
        assert result is not None
        assert result["param"] == "Filter_Cutoff"

    def test_resolve_not_found(self, cc_map) -> None:
        result = cc_map.resolve_param("TestSynth", "Nonexistent")
        assert result is None

    def test_resolve_wrong_plugin(self, cc_map) -> None:
        result = cc_map.resolve_param("WrongPlugin", "Filter_Cutoff")
        assert result is None

    def test_list_params(self, cc_map) -> None:
        params = cc_map.list_params("TestSynth")
        assert params is not None
        assert len(params) == 4
        names = [p["param"] for p in params]
        assert "Filter_Cutoff" in names

    def test_list_params_unknown(self, cc_map) -> None:
        assert cc_map.list_params("Unknown") is None

    def test_load_all_maps(self, tmp_path: Path) -> None:
        from src.preset_loader.loader import CCParamMap

        for name, plugin in [("a_cc_map.json", "PlugA"), ("b_cc_map.json", "PlugB")]:
            data = {
                "plugin": plugin,
                "params": {"Param1": {"cc": 14, "position": 1}},
                "note": "",
                "total_params": 1,
            }
            (tmp_path / name).write_text(json.dumps(data), encoding="utf-8")

        m = CCParamMap()
        loaded = m.load_all_maps(tmp_path)
        assert len(loaded) == 2


class TestSetParam:
    def test_set_param_found(self, cc_map) -> None:
        from src.preset_loader.loader import set_param

        port = MagicMock()
        result = set_param(port, cc_map, "TestSynth", "Filter_Cutoff", 100)
        assert result["status"] == "ok"
        assert result["cc"] == 39
        assert result["value"] == 100
        port.send_message.assert_called_once()

    def test_set_param_not_found(self, cc_map) -> None:
        from src.preset_loader.loader import set_param

        port = MagicMock()
        result = set_param(port, cc_map, "TestSynth", "Nonexistent", 50)
        assert "error" in result

    def test_sweep_param(self, cc_map) -> None:
        from src.preset_loader.loader import sweep_param

        port = MagicMock()
        result = sweep_param(
            port, cc_map, "TestSynth", "Filter_Cutoff",
            start=0, end=127, steps=4, duration_ms=100,
        )
        assert result["status"] == "ok"
        assert result["steps"] == 4
        # 5 messages (0, 32, 64, 95, 127) for 4 steps
        assert port.send_message.call_count == 5

    def test_sweep_param_not_found(self, cc_map) -> None:
        from src.preset_loader.loader import sweep_param

        port = MagicMock()
        result = sweep_param(port, cc_map, "TestSynth", "Unknown", steps=4, duration_ms=50)
        assert "error" in result
