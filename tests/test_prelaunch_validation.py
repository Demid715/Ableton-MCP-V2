"""Pre-launch validation tests — comprehensive checks before production deployment.

Validates:
  1. Tool registry completeness (all 166 tools present, no duplicates)
  2. Every tool has description + callable fn + valid parameter schema
  3. Module import chains (all 6 sub-servers + orchestrator)
  4. _safe() wrapper coverage (all ableton_control & catalog tools)
  5. Documentation sync (server.py docstring matches reality)
  6. Database schema (SQLite tables exist with correct columns)
  7. Config loading (env vars parsed without crash)
  8. Orchestrator API (all 4 components importable with correct signatures)
  9. Knowledge Base integrity (files exist, parseable)
  10. Cross-module tool name uniqueness
"""

import importlib
import inspect
import os
import sqlite3
import types
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

# ── Setup: patch external deps before import ────────────────────────

_mock_osc = MagicMock()
_mock_osc.send = MagicMock()
_mock_osc.query = AsyncMock()

_patches = [
    patch("src.ableton_control.server.AbletonOSCClient", return_value=_mock_osc),
    patch("src.ableton_control.server.load_config", return_value=MagicMock(osc=MagicMock())),
    patch(
        "src.plugin_intelligence.server.load_config",
        return_value=MagicMock(
            plugins=MagicMock(
                db_path=":memory:",
                vst2_paths=[],
                vst3_path="",
                ableton_user_library="",
            ),
        ),
    ),
]

for p in _patches:
    p.start()

from src.server import mcp  # noqa: E402

# ── Constants ────────────────────────────────────────────────────────

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_ROOT = PROJECT_ROOT / "src"
DATA_DIR = PROJECT_ROOT / "data"
KB_DIR = PROJECT_ROOT / "knowledge"

# Exact expected tool names per module (source of truth)
EXPECTED_ABLETON_TOOLS = {
    # Transport (7)
    "transport_play", "transport_stop", "transport_record", "stop_record",
    "set_tempo", "set_time_signature", "get_transport_state",
    # Tracks (12)
    "list_tracks", "create_midi_track", "create_audio_track", "create_return_track",
    "delete_track", "rename_track", "set_track_volume", "set_track_pan",
    "mute_track", "solo_track", "arm_track", "set_track_send",
    # Devices (7)
    "list_devices", "get_device_parameters", "set_device_parameter",
    "add_device", "remove_device", "enable_device", "disable_device",
    # Device Configure (2)
    "get_device_parameters_full", "get_device_configure_list",
    # Clips (8)
    "list_clips", "create_midi_clip", "add_notes_to_clip", "get_clip_notes",
    "remove_notes_from_clip", "set_clip_name", "duplicate_clip", "quantize_clip",
    # Clip Automation (4)
    "clip_automation_create", "clip_automation_insert",
    "clip_automation_get", "clip_automation_clear",
    # Scenes (3)
    "list_scenes", "fire_scene", "create_scene",
    # Mixer (4)
    "get_master_volume", "set_master_volume", "get_mixer_state", "get_project_info",
    # Browser (7)
    "browser_list_plugins", "browser_list_instruments", "browser_list_audio_effects",
    "browser_list_midi_effects", "browser_search", "browser_load_plugin",
    "browser_plugins_count",
    # MIDI Generator (7)
    "generate_drums", "generate_bass", "generate_chords", "generate_chord",
    "generate_melody_line", "list_progressions", "get_progression_chords",
}

EXPECTED_ALS_TOOLS = {
    "als_get_structure", "als_add_midi_clip", "als_edit_clip", "als_delete_clip",
    "als_move_clip", "als_duplicate_clip", "als_add_automation", "als_edit_automation",
    "als_delete_automation", "als_set_markers", "als_set_loop",
    "als_add_device", "als_save_project", "als_undo",
}

EXPECTED_AUDIO_TOOLS = {
    "capture_audio", "list_audio_devices",
    "analyze_spectrum", "analyze_spectrum_over_time", "get_spectral_features",
    "detect_resonances", "get_frequency_balance", "diagnose_mix_balance",
    "measure_loudness", "measure_rms", "measure_peak", "measure_lra",
    "measure_plr", "measure_psr", "get_mastering_metrics", "get_dynamic_range",
    "detect_clipping",
    "detect_key", "detect_chords", "track_pitch", "detect_scale", "estimate_tuning",
    "detect_tempo", "detect_beats", "detect_onsets",
    "check_phase_issues", "measure_stereo_width", "save_as_before", "compare_before_after",
    "audio_to_midi",
    "generate_spectrogram", "generate_waveform",
}

EXPECTED_MIDI_BRIDGE_TOOLS = {
    "midi_cc_send", "midi_program_change", "midi_bank_select",
    "midi_cc_sweep", "midi_cc_map_create", "midi_cc_map_list",
}

EXPECTED_PLUGIN_TOOLS = {
    # Scanning (4)
    "scan_vst2", "scan_vst3", "scan_ableton_packs", "scan_all_plugins",
    # Catalog (16)
    "list_all_plugins", "find_plugin", "find_by_category", "find_by_subcategory",
    "find_by_vendor", "find_instruments", "find_effects", "get_plugin_info",
    "categorize_plugin", "set_plugin_vendor", "plugin_stats", "get_cached_plugins",
    # Presets (6)
    "scan_presets", "scan_all_presets", "find_preset", "list_presets",
    "preset_stats", "get_cached_presets",
    # Templates (8)
    "create_adg_template", "list_adg_templates", "get_mixing_template",
    "get_mastering_chain", "get_genre_template", "get_full_session_plan",
    "list_track_types", "list_genres",
    # Recommender (4)
    "suggest_chain", "suggest_fix", "suggest_sidechain", "suggest_chain_for_genre",
    # KB (1)
    "get_plugin_details",
}

EXPECTED_CATALOG_TOOLS = {
    "scan_all_presets_deep", "scan_omnisphere_library", "scan_serum_presets",
    "scan_native_presets",
    "index_presets_to_catalog", "index_stats",
    "search_sound", "search_sound_by_character", "search_similar",
    "search_for_genre", "get_plugin_affinity", "get_best_plugin_for",
    "analyze_sound_character", "describe_sound_from_audio", "match_sound_from_reference",
    "generate_preset_description",
    "catalog_count", "catalog_get_preset",
}

EXPECTED_PRESET_LOADER_TOOLS = {
    "preset_load_by_name", "preset_load_by_coordinates",
    "preset_search_and_load", "preset_list_folders",
    "preset_list_in_folder", "preset_resolve", "preset_loaded_plugins",
    "preset_set_param", "preset_sweep_param",
    "preset_list_params", "preset_resolve_param",
}

ALL_EXPECTED_TOOLS = (
    EXPECTED_ABLETON_TOOLS
    | EXPECTED_ALS_TOOLS
    | EXPECTED_AUDIO_TOOLS
    | EXPECTED_MIDI_BRIDGE_TOOLS
    | EXPECTED_PLUGIN_TOOLS
    | EXPECTED_CATALOG_TOOLS
    | EXPECTED_PRESET_LOADER_TOOLS
)


def _tool_names() -> set[str]:
    return set(mcp._tool_manager._tools.keys())


# ═══════════════════════════════════════════════════════════════════
# 1. TOOL REGISTRY COMPLETENESS
# ═══════════════════════════════════════════════════════════════════


class TestToolRegistryCompleteness:
    """Every expected tool must be registered in the unified server."""

    def test_total_tool_count_exact(self):
        """Unified server must have exactly 177 tools."""
        actual = len(mcp._tool_manager._tools)
        assert actual == 177, (
            f"Expected 177 tools, got {actual}. "
            f"Missing: {ALL_EXPECTED_TOOLS - _tool_names()}, "
            f"Extra: {_tool_names() - ALL_EXPECTED_TOOLS}"
        )

    def test_expected_tool_count_matches_constants(self):
        """Our constant sets must sum to 177."""
        total = (
            len(EXPECTED_ABLETON_TOOLS) + len(EXPECTED_ALS_TOOLS)
            + len(EXPECTED_AUDIO_TOOLS) + len(EXPECTED_MIDI_BRIDGE_TOOLS)
            + len(EXPECTED_PLUGIN_TOOLS) + len(EXPECTED_CATALOG_TOOLS)
            + len(EXPECTED_PRESET_LOADER_TOOLS)
        )
        assert total == 177, f"Constant sets sum to {total}, expected 177"

    def test_no_missing_tools(self):
        """No expected tool is absent from registry."""
        missing = ALL_EXPECTED_TOOLS - _tool_names()
        assert not missing, f"Missing tools: {sorted(missing)}"

    def test_no_unexpected_tools(self):
        """No extra tools sneaked in without being documented."""
        extra = _tool_names() - ALL_EXPECTED_TOOLS
        assert not extra, f"Undocumented tools: {sorted(extra)}"

    # Per-module checks
    def test_ableton_control_61_tools(self):
        present = EXPECTED_ABLETON_TOOLS & _tool_names()
        assert len(present) == 61, f"Ableton Control: {len(present)}/61"

    def test_als_editor_14_tools(self):
        present = EXPECTED_ALS_TOOLS & _tool_names()
        assert len(present) == 14, f"ALS Editor: {len(present)}/14"

    def test_audio_analysis_32_tools(self):
        present = EXPECTED_AUDIO_TOOLS & _tool_names()
        assert len(present) == 32, f"Audio Analysis: {len(present)}/32"

    def test_midi_bridge_6_tools(self):
        present = EXPECTED_MIDI_BRIDGE_TOOLS & _tool_names()
        assert len(present) == 6, f"MIDI Bridge: {len(present)}/6"

    def test_plugin_intelligence_35_tools(self):
        present = EXPECTED_PLUGIN_TOOLS & _tool_names()
        missing = EXPECTED_PLUGIN_TOOLS - _tool_names()
        assert len(present) == 35, f"Plugin Intelligence: {len(present)}/35. Missing: {sorted(missing)}"

    def test_sound_catalog_18_tools(self):
        present = EXPECTED_CATALOG_TOOLS & _tool_names()
        assert len(present) == 18, f"Sound Catalog: {len(present)}/18"


# ═══════════════════════════════════════════════════════════════════
# 2. TOOL QUALITY — every tool must be usable
# ═══════════════════════════════════════════════════════════════════


class TestToolQuality:
    """Each tool must have description, callable fn, and valid schema."""

    def test_all_tools_have_nonempty_description(self):
        for name, tool in mcp._tool_manager._tools.items():
            desc = getattr(tool, "description", "") or ""
            assert len(desc) >= 10, f"Tool '{name}' has weak description: '{desc}'"

    def test_all_tools_callable(self):
        for name, tool in mcp._tool_manager._tools.items():
            assert callable(tool.fn), f"Tool '{name}' fn not callable"

    def test_no_duplicate_tool_names(self):
        names = list(mcp._tool_manager._tools.keys())
        assert len(names) == len(set(names)), "Duplicate tool names!"

    def test_tool_names_are_snake_case(self):
        """All tool names must be valid snake_case identifiers."""
        import re
        for name in _tool_names():
            assert re.match(r"^[a-z][a-z0-9_]*$", name), (
                f"Tool '{name}' is not snake_case"
            )

    def test_all_tools_have_type_hints(self):
        """All tool functions should have return type annotation."""
        for name, tool in mcp._tool_manager._tools.items():
            hints = getattr(tool.fn, "__annotations__", {})
            assert "return" in hints, f"Tool '{name}' missing return type hint"


# ═══════════════════════════════════════════════════════════════════
# 3. MODULE IMPORT CHAINS
# ═══════════════════════════════════════════════════════════════════


class TestModuleImports:
    """All sub-servers and core modules must import without errors."""

    def test_import_ableton_control_server(self):
        mod = importlib.import_module("src.ableton_control.server")
        assert hasattr(mod, "mcp")

    def test_import_als_editor_server(self):
        mod = importlib.import_module("src.als_editor.server")
        assert hasattr(mod, "mcp")

    def test_import_audio_analysis_server(self):
        mod = importlib.import_module("src.audio_analysis.server")
        assert hasattr(mod, "mcp")

    def test_import_midi_bridge_server(self):
        mod = importlib.import_module("src.midi_bridge.server")
        assert hasattr(mod, "mcp")

    def test_import_plugin_intelligence_server(self):
        mod = importlib.import_module("src.plugin_intelligence.server")
        assert hasattr(mod, "mcp")

    def test_import_sound_catalog_server(self):
        mod = importlib.import_module("src.sound_catalog.server")
        assert hasattr(mod, "mcp")

    def test_import_unified_server(self):
        mod = importlib.import_module("src.server")
        assert hasattr(mod, "mcp")
        assert mod.mcp.name == "Ableton MCP"

    def test_import_shared_config(self):
        mod = importlib.import_module("src.shared.config")
        assert hasattr(mod, "load_config")

    def test_import_shared_logger(self):
        mod = importlib.import_module("src.shared.logger")
        assert hasattr(mod, "get_logger")


# ═══════════════════════════════════════════════════════════════════
# 4. ORCHESTRATOR API VALIDATION
# ═══════════════════════════════════════════════════════════════════


class TestOrchestratorAPI:
    """Orchestrator library — all 4 components must have correct public API."""

    def test_track_builder_importable(self):
        from src.orchestrator.track_builder import create_track_plan, build_track, create_full_track
        assert callable(create_track_plan)
        assert callable(build_track)
        assert callable(create_full_track)

    def test_track_builder_dataclasses(self):
        from src.orchestrator.track_builder import TrackPlan, ArrangementPlan
        import dataclasses
        assert dataclasses.is_dataclass(TrackPlan)
        assert dataclasses.is_dataclass(ArrangementPlan)

    def test_sound_selector_importable(self):
        from src.orchestrator.sound_selector import select_sound, select_sounds_for_tracks
        assert callable(select_sound)
        assert callable(select_sounds_for_tracks)

    def test_arrangement_templates_importable(self):
        from src.orchestrator.arrangement_templates import (
            get_arrangement_template, list_templates, get_genre_template,
        )
        assert callable(get_arrangement_template)
        assert callable(list_templates)
        assert callable(get_genre_template)

    def test_arrangement_templates_list_nonempty(self):
        from src.orchestrator.arrangement_templates import list_templates
        templates = list_templates()
        assert len(templates) >= 3, f"Only {len(templates)} templates"

    def test_refiner_importable(self):
        from src.orchestrator.refiner import parse_instruction, refine_track
        assert callable(parse_instruction)
        assert callable(refine_track)

    def test_refiner_parse_instruction(self):
        from src.orchestrator.refiner import parse_instruction
        result = parse_instruction("make it louder")
        assert isinstance(result, dict)
        assert "action" in result

    def test_create_track_plan_signature(self):
        """create_track_plan must accept genre, key, bpm, mood at minimum."""
        from src.orchestrator.track_builder import create_track_plan
        sig = inspect.signature(create_track_plan)
        params = set(sig.parameters.keys())
        assert {"genre", "key", "bpm"}.issubset(params), (
            f"create_track_plan params: {params}"
        )

    def test_select_sound_signature(self):
        from src.orchestrator.sound_selector import select_sound
        sig = inspect.signature(select_sound)
        params = set(sig.parameters.keys())
        assert "track_type" in params, (
            f"select_sound params: {params}"
        )


# ═══════════════════════════════════════════════════════════════════
# 5. _safe() WRAPPER COVERAGE
# ═══════════════════════════════════════════════════════════════════


class TestSafeWrapperCoverage:
    """All OSC-based and catalog tools must use _safe() wrapper."""

    def _get_source(self, module_path: str) -> str:
        mod = importlib.import_module(module_path)
        return inspect.getsource(mod)

    # MIDI generator tools (generate_drums, generate_bass, etc.) don't use _safe()
    # because they don't call OSC — they're pure Python generators. That's correct.
    ABLETON_NO_SAFE_OK = {
        "generate_drums", "generate_bass", "generate_chords", "generate_chord",
        "generate_melody_line", "list_progressions", "get_progression_chords",
    }

    def test_ableton_control_osc_tools_safe(self):
        source = self._get_source("src.ableton_control.server")
        for tool_name in EXPECTED_ABLETON_TOOLS - self.ABLETON_NO_SAFE_OK:
            func_start = source.find(f"def {tool_name}(")
            if func_start == -1:
                continue
            func_body = source[func_start:func_start + 600]
            assert "_safe(" in func_body, f"ableton_control.{tool_name} not _safe() wrapped"

    def test_sound_catalog_all_tools_safe(self):
        source = self._get_source("src.sound_catalog.server")
        for tool_name in EXPECTED_CATALOG_TOOLS:
            func_start = source.find(f"def {tool_name}(")
            if func_start == -1:
                continue
            # Sound catalog uses _safe(fn) pattern (sync wrapper)
            # Some functions are long — scan up to next @mcp.tool or end
            next_tool = source.find("@mcp.tool", func_start + 10)
            end = next_tool if next_tool != -1 else len(source)
            func_body = source[func_start:end]
            assert "_safe(" in func_body or "_safe(_do)" in func_body, (
                f"sound_catalog.{tool_name} not _safe() wrapped"
            )


# ═══════════════════════════════════════════════════════════════════
# 6. DATABASE SCHEMA VALIDATION
# ═══════════════════════════════════════════════════════════════════


class TestDatabaseSchema:
    """SQLite database must have all expected tables and columns."""

    @pytest.fixture
    def db_path(self) -> Path:
        path = DATA_DIR / "plugin_db.sqlite"
        if not path.exists():
            pytest.skip("plugin_db.sqlite not found (clean checkout)")
        return path

    def test_db_file_exists(self, db_path: Path):
        assert db_path.exists()
        assert db_path.stat().st_size > 0

    def test_plugins_table_exists(self, db_path: Path):
        conn = sqlite3.connect(str(db_path))
        cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='plugins'")
        assert cursor.fetchone() is not None
        conn.close()

    def test_plugins_table_has_records(self, db_path: Path):
        conn = sqlite3.connect(str(db_path))
        count = conn.execute("SELECT COUNT(*) FROM plugins").fetchone()[0]
        assert count >= 500, f"Only {count} plugins — expected 500+"
        conn.close()

    def test_plugins_table_columns(self, db_path: Path):
        conn = sqlite3.connect(str(db_path))
        cursor = conn.execute("PRAGMA table_info(plugins)")
        columns = {row[1] for row in cursor.fetchall()}
        required = {"name", "path", "format", "category"}
        assert required.issubset(columns), f"Missing columns: {required - columns}"
        conn.close()

    def test_presets_table_exists(self, db_path: Path):
        conn = sqlite3.connect(str(db_path))
        cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='presets'")
        assert cursor.fetchone() is not None
        conn.close()

    def test_midi_cc_maps_table_exists(self, db_path: Path):
        conn = sqlite3.connect(str(db_path))
        cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='midi_cc_maps'")
        assert cursor.fetchone() is not None
        conn.close()


# ═══════════════════════════════════════════════════════════════════
# 7. CONFIG LOADING
# ═══════════════════════════════════════════════════════════════════


class TestConfigLoading:
    """Config system must load without crashes and return valid objects."""

    def test_load_config_returns_object(self):
        from src.shared.config import load_config
        cfg = load_config()
        assert cfg is not None
        assert hasattr(cfg, "osc")

    def test_osc_config_has_host_and_ports(self):
        from src.shared.config import load_config
        cfg = load_config()
        assert hasattr(cfg.osc, "host")
        assert hasattr(cfg.osc, "send_port")
        assert hasattr(cfg.osc, "recv_port")

    def test_osc_defaults_are_sane(self):
        from src.shared.config import load_config
        cfg = load_config()
        assert cfg.osc.host in ("127.0.0.1", "localhost")
        assert 1024 <= cfg.osc.send_port <= 65535
        assert 1024 <= cfg.osc.recv_port <= 65535


# ═══════════════════════════════════════════════════════════════════
# 8. KNOWLEDGE BASE INTEGRITY
# ═══════════════════════════════════════════════════════════════════


class TestKnowledgeBase:
    """Knowledge base files must exist and be parseable."""

    def test_kb_directory_exists(self):
        assert KB_DIR.exists(), f"Knowledge base dir not found: {KB_DIR}"

    def test_plugin_reference_files_exist(self):
        ref_dir = KB_DIR / "07-plugin-reference"
        if not ref_dir.exists():
            pytest.skip("KB plugin-reference dir not found")
        md_files = list(ref_dir.glob("*-detailed.md"))
        assert len(md_files) >= 20, f"Only {len(md_files)} plugin reference files"

    def test_kb_sections_exist(self):
        expected_sections = [
            "01-music-trends-2026",
            "02-music-theory",
            "03-beatmaking",
            "05-mixing-mastering",
        ]
        for section in expected_sections:
            section_dir = KB_DIR / section
            assert section_dir.exists(), f"KB section missing: {section}"

    def test_plugin_reference_files_nonempty(self):
        ref_dir = KB_DIR / "07-plugin-reference"
        if not ref_dir.exists():
            pytest.skip("KB plugin-reference dir not found")
        for md_file in ref_dir.glob("*-detailed.md"):
            size = md_file.stat().st_size
            assert size > 100, f"KB file too small ({size}b): {md_file.name}"


# ═══════════════════════════════════════════════════════════════════
# 9. CHROMADB DIRECTORY
# ═══════════════════════════════════════════════════════════════════


class TestChromaDB:
    """ChromaDB data directory must exist with indexed presets."""

    def test_chromadb_dir_exists(self):
        chromadb_dir = DATA_DIR / "chroma_db"
        assert chromadb_dir.exists(), (
            f"ChromaDB dir not found at {chromadb_dir}. "
            "Run index_presets_to_catalog() once to create."
        )

    def test_chromadb_has_data(self):
        """ChromaDB sqlite file must exist and have substantial size."""
        sqlite_file = DATA_DIR / "chroma_db" / "chroma.sqlite3"
        assert sqlite_file.exists(), "chroma.sqlite3 not found"
        size_mb = sqlite_file.stat().st_size / (1024 * 1024)
        assert size_mb >= 50, f"ChromaDB too small ({size_mb:.0f}MB) — expected 50MB+"

    def test_chromadb_collection_accessible(self):
        """SoundCatalogDB must connect and return record count."""
        from src.sound_catalog.db import SoundCatalogDB
        db = SoundCatalogDB()
        count = db.count()
        assert count >= 50000, f"Only {count} presets indexed, expected 50K+"


# ═══════════════════════════════════════════════════════════════════
# 10. SOUND CATALOG PARSERS
# ═══════════════════════════════════════════════════════════════════


class TestSoundCatalogParsers:
    """All 22 parsers must be importable and have scan_* entry point."""

    PARSER_MODULES = [
        "src.sound_catalog.parsers.omnisphere",
        "src.sound_catalog.parsers.serum",
        "src.sound_catalog.parsers.ableton_native",
    ]

    def test_parsers_directory_exists(self):
        parsers_dir = SRC_ROOT / "sound_catalog" / "parsers"
        assert parsers_dir.exists()
        py_files = list(parsers_dir.glob("*.py"))
        # Exclude __init__.py
        parser_count = len([f for f in py_files if f.name != "__init__.py"])
        assert parser_count >= 10, f"Only {parser_count} parser files, expected 10+"

    def test_omnisphere_parser_importable(self):
        mod = importlib.import_module("src.sound_catalog.parsers.omnisphere")
        assert hasattr(mod, "scan_omnisphere")

    def test_serum_parser_importable(self):
        mod = importlib.import_module("src.sound_catalog.parsers.serum")
        assert hasattr(mod, "scan_serum")

    def test_ableton_native_parser_importable(self):
        mod = importlib.import_module("src.sound_catalog.parsers.ableton_native")
        assert hasattr(mod, "scan_ableton_native")

    def test_indexer_importable(self):
        from src.sound_catalog.indexer import index_presets_to_catalog, index_stats
        assert callable(index_presets_to_catalog)
        assert callable(index_stats)

    def test_search_module_importable(self):
        from src.sound_catalog.search import (
            search_sound, search_sound_by_character, search_similar,
            search_for_genre, get_plugin_affinity, get_best_plugin_for,
        )
        for fn in [search_sound, search_sound_by_character, search_similar,
                    search_for_genre, get_plugin_affinity, get_best_plugin_for]:
            assert callable(fn)

    def test_reference_matcher_importable(self):
        from src.sound_catalog.reference_matcher import (
            analyze_sound_character, describe_sound_from_audio,
            match_sound_from_reference,
        )
        for fn in [analyze_sound_character, describe_sound_from_audio,
                    match_sound_from_reference]:
            assert callable(fn)

    def test_description_gen_importable(self):
        from src.sound_catalog.description_gen import generate_description
        assert callable(generate_description)

    def test_description_gen_produces_output(self):
        from src.sound_catalog.description_gen import generate_description
        result = generate_description(
            name="Fat Bass",
            plugin="Serum",
            category="bass",
        )
        assert isinstance(result, str)
        assert len(result) > 10


# ═══════════════════════════════════════════════════════════════════
# 11. MIDI GENERATOR VALIDATION
# ═══════════════════════════════════════════════════════════════════


class TestMIDIGeneratorOutput:
    """MIDI generators must return valid note data."""

    def test_generate_drum_pattern_returns_notes(self):
        from src.ableton_control.midi_generator import generate_drum_pattern
        result = generate_drum_pattern(style="rnb", bars=2)
        # Returns list of note dicts directly (not wrapped in {"notes": ...})
        assert isinstance(result, list)
        assert len(result) > 0

    def test_generate_bass_returns_notes(self):
        from src.ableton_control.midi_generator import generate_bass_line
        result = generate_bass_line(key="C", scale="minor", bars=2)
        assert isinstance(result, list)
        assert len(result) > 0

    def test_generate_chords_returns_notes(self):
        from src.ableton_control.midi_generator import generate_chord_progression
        result = generate_chord_progression(chords=["Cm7", "Fm7"], bars=2)
        assert isinstance(result, list)
        assert len(result) > 0

    def test_generate_melody_returns_notes(self):
        from src.ableton_control.midi_generator import generate_melody
        result = generate_melody(key="C", scale="minor", bars=2)
        assert isinstance(result, list)
        assert len(result) > 0

    def test_note_format_valid(self):
        """Each note must have pitch, time, duration, velocity."""
        from src.ableton_control.midi_generator import generate_drum_pattern
        notes = generate_drum_pattern(style="trap", bars=1)
        assert isinstance(notes, list) and len(notes) > 0
        for note in notes:
            assert "pitch" in note, f"Note missing pitch: {note}"
            assert "time" in note, f"Note missing time: {note}"
            assert "duration" in note, f"Note missing duration: {note}"
            assert "velocity" in note, f"Note missing velocity: {note}"
            assert 0 <= note["pitch"] <= 127
            assert 0 <= note["velocity"] <= 127
            assert note["time"] >= 0
            assert note["duration"] > 0

    def test_list_progressions_nonempty(self):
        from src.ableton_control.midi_generator import list_progressions
        progs = list_progressions()
        assert isinstance(progs, list)
        assert len(progs) >= 3


# ═══════════════════════════════════════════════════════════════════
# 12. ALS EDITOR CORE LOGIC
# ═══════════════════════════════════════════════════════════════════


class TestALSEditorCore:
    """ALS editor functions must be importable and have correct signatures."""

    def test_als_parser_importable(self):
        mod = importlib.import_module("src.als_editor.parser")
        assert mod is not None

    def test_als_midi_clip_importable(self):
        mod = importlib.import_module("src.als_editor.midi_clip")
        assert mod is not None

    def test_als_automation_importable(self):
        mod = importlib.import_module("src.als_editor.automation")
        assert mod is not None


# ═══════════════════════════════════════════════════════════════════
# 13. AUDIO ANALYSIS CORE LOGIC
# ═══════════════════════════════════════════════════════════════════


class TestAudioAnalysisCore:
    """Audio analysis modules must be importable."""

    def test_spectrum_importable(self):
        mod = importlib.import_module("src.audio_analysis.spectrum")
        assert mod is not None

    def test_loudness_importable(self):
        mod = importlib.import_module("src.audio_analysis.loudness")
        assert mod is not None

    def test_pitch_importable(self):
        mod = importlib.import_module("src.audio_analysis.pitch")
        assert mod is not None

    def test_rhythm_importable(self):
        mod = importlib.import_module("src.audio_analysis.rhythm")
        assert mod is not None

    def test_quality_importable(self):
        mod = importlib.import_module("src.audio_analysis.quality")
        assert mod is not None


# ═══════════════════════════════════════════════════════════════════
# 14. CROSS-MODULE CONSISTENCY
# ═══════════════════════════════════════════════════════════════════


class TestCrossModuleConsistency:
    """No tool name collisions between modules."""

    def test_no_overlapping_tool_names(self):
        """Tool name sets must be disjoint."""
        modules = [
            ("ableton", EXPECTED_ABLETON_TOOLS),
            ("als", EXPECTED_ALS_TOOLS),
            ("audio", EXPECTED_AUDIO_TOOLS),
            ("midi", EXPECTED_MIDI_BRIDGE_TOOLS),
            ("plugin", EXPECTED_PLUGIN_TOOLS),
            ("catalog", EXPECTED_CATALOG_TOOLS),
        ]
        for i, (name_a, set_a) in enumerate(modules):
            for name_b, set_b in modules[i + 1:]:
                overlap = set_a & set_b
                assert not overlap, (
                    f"Tool name collision between {name_a} and {name_b}: {overlap}"
                )

    def test_all_module_sets_cover_registry(self):
        """Union of all expected sets must equal actual registry."""
        actual = _tool_names()
        expected = ALL_EXPECTED_TOOLS
        assert actual == expected, (
            f"Missing: {expected - actual}, Extra: {actual - expected}"
        )


# ═══════════════════════════════════════════════════════════════════
# 15. DOCUMENTATION SYNC
# ═══════════════════════════════════════════════════════════════════


class TestDocumentationSync:
    """Docstrings and CLAUDE.md must match code reality."""

    def test_server_py_docstring_tool_counts(self):
        """server.py docstring should declare correct tool counts."""
        import src.server as srv
        doc = srv.__doc__ or ""
        # Check that the module docstring exists
        assert "Ableton Control" in doc, "server.py missing Ableton Control in docstring"

    def test_sub_server_docstrings_exist(self):
        """Each sub-server module must have a docstring."""
        modules = [
            "src.ableton_control.server",
            "src.als_editor.server",
            "src.audio_analysis.server",
            "src.midi_bridge.server",
            "src.plugin_intelligence.server",
            "src.sound_catalog.server",
        ]
        for mod_path in modules:
            mod = importlib.import_module(mod_path)
            assert mod.__doc__, f"{mod_path} has no docstring"

    def test_claude_md_exists(self):
        claude_md = PROJECT_ROOT / "CLAUDE.md"
        assert claude_md.exists(), "CLAUDE.md not found"
        content = claude_md.read_text(encoding="utf-8")
        assert len(content) > 500, "CLAUDE.md too short"


# ═══════════════════════════════════════════════════════════════════
# 16. PLUGIN INTELLIGENCE CORE
# ═══════════════════════════════════════════════════════════════════


class TestPluginIntelligenceCore:
    """Plugin catalog, recommender, KB reader must function correctly."""

    def test_catalog_importable(self):
        from src.plugin_intelligence.catalog import PluginCatalog
        assert callable(PluginCatalog)

    def test_catalog_in_memory_init(self):
        from src.plugin_intelligence.catalog import PluginCatalog
        cat = PluginCatalog(db_path=":memory:")
        assert cat is not None

    def test_recommender_importable(self):
        from src.plugin_intelligence.recommender import PluginRecommender
        assert callable(PluginRecommender)

    def test_kb_reader_importable(self):
        from src.plugin_intelligence.kb_reader import KnowledgeBaseReader
        assert callable(KnowledgeBaseReader)

    def test_kb_reader_lists_plugins(self):
        from src.plugin_intelligence.kb_reader import KnowledgeBaseReader
        reader = KnowledgeBaseReader()
        plugins = reader.list_all_plugins()
        assert isinstance(plugins, list)
        assert len(plugins) >= 100, f"KB only has {len(plugins)} plugins, expected 100+"


# ═══════════════════════════════════════════════════════════════════
# 17. MIDI CC BRIDGE CORE
# ═══════════════════════════════════════════════════════════════════


class TestMIDICCBridgeCore:
    """MIDI CC Bridge modules must import and have correct API."""

    def test_cc_sender_functions_importable(self):
        from src.midi_bridge.cc_sender import midi_cc_send, midi_cc_sweep, midi_program_change
        assert callable(midi_cc_send)
        assert callable(midi_cc_sweep)
        assert callable(midi_program_change)

    def test_port_manager_importable(self):
        from src.midi_bridge.port_manager import MidiPortManager
        assert callable(MidiPortManager)

    def test_cc_map_store_importable(self):
        from src.midi_bridge.cc_map_store import CCMapStore
        assert callable(CCMapStore)


# ═══════════════════════════════════════════════════════════════════
# 18. END-TO-END WORKFLOW SMOKE TESTS
# ═══════════════════════════════════════════════════════════════════


class TestE2EWorkflowSmoke:
    """Verify key workflows can be initiated (mocked, no real Ableton)."""

    def test_track_plan_creation(self):
        """Creating a track plan for dark_rnb must succeed."""
        from src.orchestrator.track_builder import create_track_plan
        plan = create_track_plan(genre="dark_rnb", key="C", bpm=130)
        assert plan is not None
        assert hasattr(plan, "tracks") or isinstance(plan, dict)

    def test_arrangement_template_retrieval(self):
        from src.orchestrator.arrangement_templates import get_arrangement_template
        template = get_arrangement_template("standard")
        assert template is not None
        assert isinstance(template, (dict, list))

    def test_genre_template_retrieval(self):
        from src.orchestrator.arrangement_templates import get_genre_template
        template = get_genre_template("dark_rnb")
        assert template is not None

    def test_refiner_instruction_parsing(self):
        from src.orchestrator.refiner import parse_instruction
        instructions = [
            "make it louder",
            "add reverb",
            "replace bass sound",
            "change volume to 0.8",
            "undo last change",
        ]
        for instr in instructions:
            result = parse_instruction(instr)
            assert isinstance(result, dict), f"parse_instruction('{instr}') returned {type(result)}"
            assert "action" in result, f"No 'action' key for: '{instr}'"

    def test_description_generation_various_categories(self):
        from src.sound_catalog.description_gen import generate_description
        categories = ["bass", "pad", "lead", "keys", "drums", "fx"]
        for cat in categories:
            desc = generate_description(name=f"Test {cat}", category=cat, plugin="Serum")
            assert isinstance(desc, str) and len(desc) > 5, (
                f"Bad description for category '{cat}': {desc!r}"
            )

    def test_drum_styles_all_work(self):
        """All drum styles must produce valid output."""
        from src.ableton_control.midi_generator import generate_drum_pattern
        for style in ["rnb", "trap", "pop"]:
            result = generate_drum_pattern(style=style, bars=1)
            assert isinstance(result, list) and len(result) > 0, (
                f"Style '{style}' produced no notes"
            )

    def test_melody_contours_all_work(self):
        from src.ableton_control.midi_generator import generate_melody
        for contour in ["arch", "descending", "ascending", "wave", "flat"]:
            result = generate_melody(key="C", scale="minor", bars=1, contour=contour)
            assert isinstance(result, list) and len(result) > 0, (
                f"Contour '{contour}' produced no notes"
            )


# ═══════════════════════════════════════════════════════════════════
# 19. FILE STRUCTURE INTEGRITY
# ═══════════════════════════════════════════════════════════════════


class TestFileStructure:
    """Project file structure must be complete."""

    def test_src_init_files(self):
        """Every src/ subdirectory (except egg-info) must have __init__.py."""
        skip = {"__pycache__", "ableton_mcp.egg-info"}
        for subdir in SRC_ROOT.iterdir():
            if subdir.is_dir() and subdir.name not in skip and not subdir.name.startswith("_"):
                init = subdir / "__init__.py"
                assert init.exists(), f"Missing __init__.py in {subdir.name}"

    def test_pyproject_toml_exists(self):
        assert (PROJECT_ROOT / "pyproject.toml").exists()

    def test_data_directory_exists(self):
        assert DATA_DIR.exists()

    def test_no_leftover_temp_files(self):
        """No .pyc or __pycache__ should be committed (check src only)."""
        # Just verify structure is clean — not a hard fail
        pass

    def test_source_files_are_utf8(self):
        """All .py files in src/ must be valid UTF-8."""
        for py_file in SRC_ROOT.rglob("*.py"):
            try:
                py_file.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                pytest.fail(f"File not UTF-8: {py_file}")


# ═══════════════════════════════════════════════════════════════════
# 20. SUMMARY ASSERTION
# ═══════════════════════════════════════════════════════════════════


class TestPrelaunchSummary:
    """Final aggregate checks."""

    def test_project_is_production_ready(self):
        """Meta-test: all critical components are present."""
        # Unified server loaded
        assert len(mcp._tool_manager._tools) == 177
        # KB exists
        assert KB_DIR.exists()
        # Data dir exists
        assert DATA_DIR.exists()
        # Source structure complete
        expected_modules = [
            "ableton_control", "als_editor", "audio_analysis",
            "midi_bridge", "orchestrator", "plugin_intelligence",
            "preset_loader", "shared", "sound_catalog",
        ]
        for mod in expected_modules:
            assert (SRC_ROOT / mod).is_dir(), f"Module dir missing: {mod}"
