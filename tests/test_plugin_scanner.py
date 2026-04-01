"""Tests for VST scanner with mock filesystem."""

import os
import sqlite3
import tempfile
from pathlib import Path

from src.plugin_intelligence.scanner import VSTScanner


def _make_file(path: Path, size_bytes: int = 1024) -> None:
    """Create a dummy file with given size."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\x00" * size_bytes)


def _make_vst2_dir(base: Path) -> Path:
    """Create a mock VST2 directory with .dll files."""
    vst_dir = base / "VST2"
    # Use names NOT in _NON_PLUGIN_DLL_PATTERNS (Serum/Diva are filtered as x86 dupes)
    _make_file(vst_dir / "TestSynth.dll", 5 * 1024 * 1024)
    _make_file(vst_dir / "Vital.dll", 3 * 1024 * 1024)
    _make_file(vst_dir / "subdir" / "TestComp.dll", 2 * 1024 * 1024)
    # Non-VST file (should be ignored)
    _make_file(vst_dir / "readme.txt", 100)
    return vst_dir


def _make_vst3_dir(base: Path) -> Path:
    """Create a mock VST3 directory with .vst3 bundles."""
    vst_dir = base / "VST3"
    vst_dir.mkdir(parents=True, exist_ok=True)
    # VST3 as directory bundle
    bundle = vst_dir / "FabFilter Pro-Q 3.vst3"
    bundle.mkdir(parents=True, exist_ok=True)
    _make_file(bundle / "Contents" / "x86_64-win" / "plugin.dll", 4 * 1024 * 1024)
    # VST3 as single file
    _make_file(vst_dir / "ValhallaVintageVerb.vst3", 2 * 1024 * 1024)
    # Non-VST3 (should be ignored)
    _make_file(vst_dir / "notes.txt", 50)
    return vst_dir


def _make_user_library(base: Path) -> Path:
    """Create a mock Ableton User Library."""
    lib = base / "User Library"
    _make_file(lib / "Presets" / "Instruments" / "My Synth.adg", 512)
    _make_file(lib / "Presets" / "Audio Effects" / "Vocal Chain.adv", 256)
    _make_file(lib / "Grooves" / "Swing 16ths.agr", 128)
    _make_file(lib / "Sets" / "Template.als", 1024)
    # Non-preset file
    _make_file(lib / "Samples" / "kick.wav", 2048)
    return lib


# --- scan_vst2 ---


def test_scan_vst2_finds_dlls():
    with tempfile.TemporaryDirectory() as tmp:
        vst_dir = _make_vst2_dir(Path(tmp))
        scanner = VSTScanner(db_path=os.path.join(tmp, "test.db"))
        results = scanner.scan_vst2([str(vst_dir)])

        assert len(results) == 3
        names = {r["name"] for r in results}
        assert names == {"TestSynth", "Vital", "TestComp"}
        scanner.close()


def test_scan_vst2_format():
    with tempfile.TemporaryDirectory() as tmp:
        vst_dir = _make_vst2_dir(Path(tmp))
        scanner = VSTScanner(db_path=os.path.join(tmp, "test.db"))
        results = scanner.scan_vst2([str(vst_dir)])

        for r in results:
            assert r["format"] == "vst2"
            assert "path" in r
            assert "size_mb" in r
            assert r["size_mb"] > 0
            assert "modified_at" in r
        scanner.close()


def test_scan_vst2_nonexistent_dir():
    with tempfile.TemporaryDirectory() as tmp:
        scanner = VSTScanner(db_path=os.path.join(tmp, "test.db"))
        results = scanner.scan_vst2(["C:/nonexistent/path"])
        assert results == []
        scanner.close()


def test_scan_vst2_empty_paths():
    with tempfile.TemporaryDirectory() as tmp:
        scanner = VSTScanner(db_path=os.path.join(tmp, "test.db"))
        results = scanner.scan_vst2([])
        assert results == []
        scanner.close()


def test_scan_vst2_multiple_paths():
    with tempfile.TemporaryDirectory() as tmp:
        dir1 = Path(tmp) / "dir1"
        dir2 = Path(tmp) / "dir2"
        _make_file(dir1 / "Plugin1.dll", 1024)
        _make_file(dir2 / "Plugin2.dll", 2048)

        scanner = VSTScanner(db_path=os.path.join(tmp, "test.db"))
        results = scanner.scan_vst2([str(dir1), str(dir2)])
        assert len(results) == 2
        scanner.close()


def test_scan_vst2_ignores_non_dll():
    with tempfile.TemporaryDirectory() as tmp:
        vst_dir = Path(tmp) / "vst"
        _make_file(vst_dir / "plugin.dll", 1024)
        _make_file(vst_dir / "readme.txt", 100)
        _make_file(vst_dir / "config.xml", 200)

        scanner = VSTScanner(db_path=os.path.join(tmp, "test.db"))
        results = scanner.scan_vst2([str(vst_dir)])
        assert len(results) == 1
        assert results[0]["name"] == "plugin"
        scanner.close()


# --- scan_vst3 ---


def test_scan_vst3_finds_bundles():
    with tempfile.TemporaryDirectory() as tmp:
        vst_dir = _make_vst3_dir(Path(tmp))
        scanner = VSTScanner(db_path=os.path.join(tmp, "test.db"))
        results = scanner.scan_vst3(str(vst_dir))

        assert len(results) == 2
        names = {r["name"] for r in results}
        assert "FabFilter Pro-Q 3" in names
        assert "ValhallaVintageVerb" in names
        scanner.close()


def test_scan_vst3_format():
    with tempfile.TemporaryDirectory() as tmp:
        vst_dir = _make_vst3_dir(Path(tmp))
        scanner = VSTScanner(db_path=os.path.join(tmp, "test.db"))
        results = scanner.scan_vst3(str(vst_dir))

        for r in results:
            assert r["format"] == "vst3"
            assert r["size_mb"] > 0
        scanner.close()


def test_scan_vst3_nonexistent():
    with tempfile.TemporaryDirectory() as tmp:
        scanner = VSTScanner(db_path=os.path.join(tmp, "test.db"))
        results = scanner.scan_vst3("C:/nonexistent/vst3")
        assert results == []
        scanner.close()


def test_scan_vst3_bundle_size():
    """VST3 bundle size should include all contents."""
    with tempfile.TemporaryDirectory() as tmp:
        vst_dir = _make_vst3_dir(Path(tmp))
        scanner = VSTScanner(db_path=os.path.join(tmp, "test.db"))
        results = scanner.scan_vst3(str(vst_dir))

        bundle = next(r for r in results if r["name"] == "FabFilter Pro-Q 3")
        # Bundle contains a 4MB file
        assert bundle["size_mb"] >= 3.0
        scanner.close()


# --- scan_ableton_packs ---


def test_scan_ableton_packs_finds_presets():
    with tempfile.TemporaryDirectory() as tmp:
        lib = _make_user_library(Path(tmp))
        scanner = VSTScanner(db_path=os.path.join(tmp, "test.db"))
        results = scanner.scan_ableton_packs(str(lib))

        assert len(results) == 4
        extensions = {r["extension"] for r in results}
        assert ".adg" in extensions
        assert ".adv" in extensions
        assert ".agr" in extensions
        assert ".als" in extensions
        scanner.close()


def test_scan_ableton_packs_ignores_wav():
    with tempfile.TemporaryDirectory() as tmp:
        lib = _make_user_library(Path(tmp))
        scanner = VSTScanner(db_path=os.path.join(tmp, "test.db"))
        results = scanner.scan_ableton_packs(str(lib))

        paths = [r["path"] for r in results]
        assert not any("kick.wav" in p for p in paths)
        scanner.close()


def test_scan_ableton_packs_nonexistent():
    with tempfile.TemporaryDirectory() as tmp:
        scanner = VSTScanner(db_path=os.path.join(tmp, "test.db"))
        results = scanner.scan_ableton_packs("C:/nonexistent/library")
        assert results == []
        scanner.close()


def test_scan_ableton_packs_has_parent_dir():
    with tempfile.TemporaryDirectory() as tmp:
        lib = _make_user_library(Path(tmp))
        scanner = VSTScanner(db_path=os.path.join(tmp, "test.db"))
        results = scanner.scan_ableton_packs(str(lib))

        for r in results:
            assert "parent_dir" in r
            assert r["parent_dir"] != ""
        scanner.close()


# --- scan_all ---


def test_scan_all_summary():
    with tempfile.TemporaryDirectory() as tmp:
        vst2_dir = _make_vst2_dir(Path(tmp))
        vst3_dir = _make_vst3_dir(Path(tmp))
        lib = _make_user_library(Path(tmp))

        scanner = VSTScanner(db_path=os.path.join(tmp, "test.db"))
        summary = scanner.scan_all(
            vst2_paths=[str(vst2_dir)],
            vst3_path=str(vst3_dir),
            user_library_path=str(lib),
        )

        assert summary["vst2_count"] == 3
        assert summary["vst3_count"] == 2
        assert summary["presets_count"] == 4
        assert summary["total"] == 9
        scanner.close()


# --- SQLite cache ---


def test_cache_plugins():
    with tempfile.TemporaryDirectory() as tmp:
        vst2_dir = _make_vst2_dir(Path(tmp))
        scanner = VSTScanner(db_path=os.path.join(tmp, "test.db"))
        scanner.scan_vst2([str(vst2_dir)])

        # Cache after scan_all
        vst3_dir = _make_vst3_dir(Path(tmp))
        lib = _make_user_library(Path(tmp))
        scanner.scan_all(
            vst2_paths=[str(vst2_dir)],
            vst3_path=str(vst3_dir),
            user_library_path=str(lib),
        )

        cached = scanner.get_cached_plugins()
        assert len(cached) == 5  # 3 vst2 + 2 vst3
        scanner.close()


def test_cache_presets():
    with tempfile.TemporaryDirectory() as tmp:
        vst2_dir = _make_vst2_dir(Path(tmp))
        vst3_dir = _make_vst3_dir(Path(tmp))
        lib = _make_user_library(Path(tmp))

        scanner = VSTScanner(db_path=os.path.join(tmp, "test.db"))
        scanner.scan_all(
            vst2_paths=[str(vst2_dir)],
            vst3_path=str(vst3_dir),
            user_library_path=str(lib),
        )

        cached = scanner.get_cached_presets()
        assert len(cached) == 4
        scanner.close()


def test_cache_persists_after_new_instance():
    with tempfile.TemporaryDirectory() as tmp:
        db_path = os.path.join(tmp, "test.db")
        vst2_dir = _make_vst2_dir(Path(tmp))
        vst3_dir = _make_vst3_dir(Path(tmp))
        lib = _make_user_library(Path(tmp))

        scanner1 = VSTScanner(db_path=db_path)
        scanner1.scan_all(
            vst2_paths=[str(vst2_dir)],
            vst3_path=str(vst3_dir),
            user_library_path=str(lib),
        )
        scanner1.close()

        # New instance should read from same DB
        scanner2 = VSTScanner(db_path=db_path)
        cached = scanner2.get_cached_plugins()
        assert len(cached) == 5
        scanner2.close()


def test_clear_cache():
    with tempfile.TemporaryDirectory() as tmp:
        vst2_dir = _make_vst2_dir(Path(tmp))
        vst3_dir = _make_vst3_dir(Path(tmp))
        lib = _make_user_library(Path(tmp))

        scanner = VSTScanner(db_path=os.path.join(tmp, "test.db"))
        scanner.scan_all(
            vst2_paths=[str(vst2_dir)],
            vst3_path=str(vst3_dir),
            user_library_path=str(lib),
        )

        scanner.clear_cache()
        assert scanner.get_cached_plugins() == []
        assert scanner.get_cached_presets() == []
        scanner.close()


def test_cache_overwrites_on_rescan():
    with tempfile.TemporaryDirectory() as tmp:
        vst2_dir = _make_vst2_dir(Path(tmp))
        db_path = os.path.join(tmp, "test.db")
        scanner = VSTScanner(db_path=db_path)

        # First scan
        scanner.scan_all(
            vst2_paths=[str(vst2_dir)],
            vst3_path="C:/nonexistent",
            user_library_path="C:/nonexistent",
        )
        assert len(scanner.get_cached_plugins()) == 3

        # Add another plugin
        _make_file(vst2_dir / "NewPlugin.dll", 1024)

        # Rescan should update cache
        scanner.scan_all(
            vst2_paths=[str(vst2_dir)],
            vst3_path="C:/nonexistent",
            user_library_path="C:/nonexistent",
        )
        assert len(scanner.get_cached_plugins()) == 4
        scanner.close()


# --- Read-only safety ---


def test_scanner_does_not_create_files_in_scan_dir():
    """Scanner must be strictly READ-ONLY on scanned directories."""
    with tempfile.TemporaryDirectory() as tmp:
        vst_dir = _make_vst2_dir(Path(tmp))
        before = set(vst_dir.rglob("*"))

        scanner = VSTScanner(db_path=os.path.join(tmp, "test.db"))
        scanner.scan_vst2([str(vst_dir)])

        after = set(vst_dir.rglob("*"))
        assert before == after, "Scanner created files in scanned directory!"
        scanner.close()


def test_db_created_in_data_dir():
    """SQLite DB should be created at the specified path, not in scan dirs."""
    with tempfile.TemporaryDirectory() as tmp:
        db_path = os.path.join(tmp, "mydata", "plugins.db")
        scanner = VSTScanner(db_path=db_path)
        assert os.path.exists(db_path)

        scanner.close()

        # Verify it's a valid SQLite DB
        conn = sqlite3.connect(db_path)
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        table_names = {t[0] for t in tables}
        assert "scanned_plugins" in table_names
        assert "scanned_presets" in table_names
        conn.close()
