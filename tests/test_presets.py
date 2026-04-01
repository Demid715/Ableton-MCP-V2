"""Tests for preset manager — scan, search, .adg creation."""

import gzip
import os
import tempfile
from pathlib import Path

from src.plugin_intelligence.presets import PresetManager, _guess_plugin_from_path, _sanitize_filename


def _make_file(path: Path, size_bytes: int = 256) -> None:
    """Create a dummy file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\x00" * size_bytes)


def _make_preset_dir(base: Path) -> Path:
    """Create a mock preset directory structure."""
    presets = base / "presets_src"
    _make_file(presets / "Serum" / "Bass" / "Deep Bass.fxp", 512)
    _make_file(presets / "Serum" / "Lead" / "Bright Lead.fxp", 256)
    _make_file(presets / "Serum" / "Pad" / "Warm Pad.vstpreset", 384)
    _make_file(presets / "Vital" / "Pluck" / "Short Pluck.fxp", 128)
    _make_file(presets / "Vital" / "Init.fxb", 1024)
    _make_file(presets / "FabFilter" / "Pro-Q" / "Vocal EQ.vstpreset", 200)
    _make_file(presets / "MyRacks" / "Vocal Chain.adg", 300)
    # Non-preset file
    _make_file(presets / "Serum" / "readme.txt", 50)
    return presets


def _make_manager(tmp: str) -> PresetManager:
    """Create a PresetManager with temp paths."""
    return PresetManager(
        db_path=os.path.join(tmp, "test.db"),
        presets_output_dir=os.path.join(tmp, "output_presets"),
    )


# --- scan_presets ---


def test_scan_presets_finds_matching():
    with tempfile.TemporaryDirectory() as tmp:
        presets_dir = _make_preset_dir(Path(tmp))
        mgr = _make_manager(tmp)
        results = mgr.scan_presets("Serum", [str(presets_dir)])
        assert len(results) == 3
        names = {r["name"] for r in results}
        assert "Deep Bass" in names
        assert "Bright Lead" in names
        assert "Warm Pad" in names
        mgr.close()


def test_scan_presets_case_insensitive_match():
    with tempfile.TemporaryDirectory() as tmp:
        presets_dir = _make_preset_dir(Path(tmp))
        mgr = _make_manager(tmp)
        results = mgr.scan_presets("serum", [str(presets_dir)])
        assert len(results) == 3
        mgr.close()


def test_scan_presets_no_match():
    with tempfile.TemporaryDirectory() as tmp:
        presets_dir = _make_preset_dir(Path(tmp))
        mgr = _make_manager(tmp)
        results = mgr.scan_presets("Omnisphere", [str(presets_dir)])
        assert results == []
        mgr.close()


def test_scan_presets_nonexistent_path():
    with tempfile.TemporaryDirectory() as tmp:
        mgr = _make_manager(tmp)
        results = mgr.scan_presets("Serum", ["C:/nonexistent/path"])
        assert results == []
        mgr.close()


def test_scan_presets_no_paths():
    with tempfile.TemporaryDirectory() as tmp:
        mgr = _make_manager(tmp)
        results = mgr.scan_presets("Serum")
        assert results == []
        mgr.close()


def test_scan_presets_ignores_non_preset_files():
    with tempfile.TemporaryDirectory() as tmp:
        presets_dir = _make_preset_dir(Path(tmp))
        mgr = _make_manager(tmp)
        results = mgr.scan_presets("Serum", [str(presets_dir)])
        paths = [r["path"] for r in results]
        assert not any("readme.txt" in p for p in paths)
        mgr.close()


def test_scan_presets_returns_correct_fields():
    with tempfile.TemporaryDirectory() as tmp:
        presets_dir = _make_preset_dir(Path(tmp))
        mgr = _make_manager(tmp)
        results = mgr.scan_presets("Serum", [str(presets_dir)])
        for r in results:
            assert "name" in r
            assert "path" in r
            assert "extension" in r
            assert "plugin_name" in r
            assert r["plugin_name"] == "Serum"
            assert "size_mb" in r
        mgr.close()


# --- scan_all_presets ---


def test_scan_all_presets():
    with tempfile.TemporaryDirectory() as tmp:
        presets_dir = _make_preset_dir(Path(tmp))
        mgr = _make_manager(tmp)
        results = mgr.scan_all_presets([str(presets_dir)])
        # 3 Serum + 2 Vital + 1 FabFilter + 1 adg = 7
        assert len(results) == 7
        mgr.close()


def test_scan_all_presets_nonexistent():
    with tempfile.TemporaryDirectory() as tmp:
        mgr = _make_manager(tmp)
        results = mgr.scan_all_presets(["C:/nonexistent"])
        assert results == []
        mgr.close()


# --- find_preset ---


def test_find_preset_by_name():
    with tempfile.TemporaryDirectory() as tmp:
        presets_dir = _make_preset_dir(Path(tmp))
        mgr = _make_manager(tmp)
        mgr.scan_all_presets([str(presets_dir)])
        results = mgr.find_preset("Bass")
        assert len(results) >= 1
        assert any("Bass" in r["name"] for r in results)
        mgr.close()


def test_find_preset_by_plugin_name():
    with tempfile.TemporaryDirectory() as tmp:
        presets_dir = _make_preset_dir(Path(tmp))
        mgr = _make_manager(tmp)
        mgr.scan_all_presets([str(presets_dir)])
        results = mgr.find_preset("Vital")
        assert len(results) >= 2
        mgr.close()


def test_find_preset_no_match():
    with tempfile.TemporaryDirectory() as tmp:
        presets_dir = _make_preset_dir(Path(tmp))
        mgr = _make_manager(tmp)
        mgr.scan_all_presets([str(presets_dir)])
        results = mgr.find_preset("ZZZNonExistent")
        assert results == []
        mgr.close()


# --- list_presets ---


def test_list_presets_all():
    with tempfile.TemporaryDirectory() as tmp:
        presets_dir = _make_preset_dir(Path(tmp))
        mgr = _make_manager(tmp)
        mgr.scan_all_presets([str(presets_dir)])
        results = mgr.list_presets()
        assert len(results) == 7
        mgr.close()


def test_list_presets_filtered():
    with tempfile.TemporaryDirectory() as tmp:
        presets_dir = _make_preset_dir(Path(tmp))
        mgr = _make_manager(tmp)
        mgr.scan_presets("Serum", [str(presets_dir)])
        results = mgr.list_presets("Serum")
        assert len(results) == 3
        mgr.close()


# --- get_preset_info ---


def test_get_preset_info():
    with tempfile.TemporaryDirectory() as tmp:
        presets_dir = _make_preset_dir(Path(tmp))
        mgr = _make_manager(tmp)
        mgr.scan_all_presets([str(presets_dir)])
        all_presets = mgr.list_presets()
        first = all_presets[0]
        info = mgr.get_preset_info(first["id"])
        assert info is not None
        assert info["name"] == first["name"]
        mgr.close()


def test_get_preset_info_not_found():
    with tempfile.TemporaryDirectory() as tmp:
        mgr = _make_manager(tmp)
        assert mgr.get_preset_info(9999) is None
        mgr.close()


# --- .adg template creation ---


def test_create_adg_template_vst2():
    with tempfile.TemporaryDirectory() as tmp:
        mgr = _make_manager(tmp)
        path = mgr.create_adg_template("Serum", "E:/Music/Serum.dll", "vst2")
        assert os.path.exists(path)
        assert path.endswith(".adg")
        # Verify it's gzip-compressed XML
        with gzip.open(path, "rb") as f:
            content = f.read().decode("utf-8")
        assert "Serum" in content
        assert "VstPluginInfo" in content
        mgr.close()


def test_create_adg_template_vst3():
    with tempfile.TemporaryDirectory() as tmp:
        mgr = _make_manager(tmp)
        path = mgr.create_adg_template("FabFilter Pro-Q 3", "E:/Music/Pro-Q.vst3", "vst3")
        assert os.path.exists(path)
        with gzip.open(path, "rb") as f:
            content = f.read().decode("utf-8")
        assert "FabFilter Pro-Q 3" in content
        assert "Vst3PluginInfo" in content
        mgr.close()


def test_create_adg_only_in_output_dir():
    """adg files must NOT be created in scan directories."""
    with tempfile.TemporaryDirectory() as tmp:
        presets_dir = _make_preset_dir(Path(tmp))
        output_dir = os.path.join(tmp, "output_presets")
        mgr = PresetManager(
            db_path=os.path.join(tmp, "test.db"),
            presets_output_dir=output_dir,
        )
        path = mgr.create_adg_template("Serum", "E:/Music/Serum.dll")
        # Must be in output_dir
        assert path.startswith(output_dir)
        # Must NOT be in presets_dir
        assert not path.startswith(str(presets_dir))
        mgr.close()


def test_create_adg_sanitizes_filename():
    with tempfile.TemporaryDirectory() as tmp:
        mgr = _make_manager(tmp)
        path = mgr.create_adg_template("Plugin: With/Bad*Chars", "/p/bad.dll")
        assert os.path.exists(path)
        # Filename should not contain unsafe chars
        filename = os.path.basename(path)
        assert ":" not in filename
        assert "/" not in filename
        assert "*" not in filename
        mgr.close()


# --- read_adg_template ---


def test_read_adg_template():
    with tempfile.TemporaryDirectory() as tmp:
        mgr = _make_manager(tmp)
        path = mgr.create_adg_template("Serum", "E:/Music/Serum.dll")
        content = mgr.read_adg_template(path)
        assert content is not None
        assert "Serum" in content
        mgr.close()


def test_read_adg_template_nonexistent():
    with tempfile.TemporaryDirectory() as tmp:
        mgr = _make_manager(tmp)
        assert mgr.read_adg_template("C:/nonexistent.adg") is None
        mgr.close()


# --- list_adg_templates ---


def test_list_adg_templates():
    with tempfile.TemporaryDirectory() as tmp:
        mgr = _make_manager(tmp)
        mgr.create_adg_template("Serum", "/p/Serum.dll")
        mgr.create_adg_template("Vital", "/p/Vital.dll")
        templates = mgr.list_adg_templates()
        assert len(templates) == 2
        names = {t["name"] for t in templates}
        assert "Serum" in names
        assert "Vital" in names
        mgr.close()


# --- cache / count ---


def test_count():
    with tempfile.TemporaryDirectory() as tmp:
        presets_dir = _make_preset_dir(Path(tmp))
        mgr = _make_manager(tmp)
        mgr.scan_all_presets([str(presets_dir)])
        mgr.create_adg_template("Serum", "/p/Serum.dll")
        stats = mgr.count()
        assert stats["scanned"] == 7
        assert stats["generated"] == 1
        assert stats["total"] == 8
        mgr.close()


def test_clear_cache():
    with tempfile.TemporaryDirectory() as tmp:
        presets_dir = _make_preset_dir(Path(tmp))
        mgr = _make_manager(tmp)
        mgr.scan_all_presets([str(presets_dir)])
        mgr.clear_cache()
        assert mgr.list_presets() == []
        mgr.close()


# --- read-only safety ---


def test_scan_does_not_modify_source_dir():
    with tempfile.TemporaryDirectory() as tmp:
        presets_dir = _make_preset_dir(Path(tmp))
        before = set(presets_dir.rglob("*"))
        mgr = _make_manager(tmp)
        mgr.scan_all_presets([str(presets_dir)])
        after = set(presets_dir.rglob("*"))
        assert before == after, "Scanner modified files in source directory!"
        mgr.close()


# --- helpers ---


def test_sanitize_filename():
    assert _sanitize_filename("Normal Name") == "Normal Name"
    assert _sanitize_filename('Bad:Name/With*Chars') == "Bad_Name_With_Chars"
    assert _sanitize_filename("") == ""


def test_guess_plugin_from_path_known():
    p = Path("E:/Music/Serum/Presets/Bass/Deep.fxp")
    assert _guess_plugin_from_path(p).lower() == "serum"


def test_guess_plugin_from_path_unknown():
    p = Path("E:/Unknown/Presets/My Preset.fxp")
    result = _guess_plugin_from_path(p)
    assert result == "Presets"  # Falls back to parent dir name
