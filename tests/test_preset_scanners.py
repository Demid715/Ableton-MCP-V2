"""Tests for Task 21: Generic Preset Scanners (Serum, .fxp, .vstpreset, Ableton native)."""

from pathlib import Path

import pytest

from src.sound_catalog.parsers.ableton_native import scan_ableton_native
from src.sound_catalog.parsers.generic import scan_fxp, scan_vstpreset
from src.sound_catalog.parsers.serum import scan_serum
from src.sound_catalog.preset_record import PresetRecord

# Real paths
SERUM_PATH = Path.home() / "Documents" / "Xfer" / "Serum Presets"
VST3_PATH = Path.home() / "Documents" / "VST3 Presets"
HAS_SERUM = (SERUM_PATH / "Presets").exists()
HAS_VST3 = VST3_PATH.exists()


# ===========================================================================
# Serum scanner — synthetic
# ===========================================================================


class TestSerumSynthetic:
    @pytest.fixture
    def serum_dir(self, tmp_path: Path) -> Path:
        """Create mock Serum Presets structure."""
        presets = tmp_path / "Presets"
        (presets / "Bass").mkdir(parents=True)
        (presets / "Bass" / "Deep Sub.fxp").write_bytes(b"\x00" * 100)
        (presets / "Bass" / "Growl.fxp").write_bytes(b"\x00" * 100)
        (presets / "Pads").mkdir(parents=True)
        (presets / "Pads" / "Warm Pad.fxp").write_bytes(b"\x00" * 100)
        (presets / "Leads").mkdir(parents=True)
        (presets / "Leads" / "Bright Lead.fxp").write_bytes(b"\x00" * 100)
        return tmp_path

    def test_scan_serum_presets(self, serum_dir: Path) -> None:
        """Finds .fxp files in Serum structure."""
        records = scan_serum(serum_path=serum_dir)
        assert len(records) == 4

    def test_serum_category(self, serum_dir: Path) -> None:
        """Categories mapped from folder names."""
        records = scan_serum(serum_path=serum_dir)
        by_name = {r.name: r for r in records}
        assert by_name["Deep Sub"].category == "bass"
        assert by_name["Warm Pad"].category == "pad"
        assert by_name["Bright Lead"].category == "lead"

    def test_serum_plugin_name(self, serum_dir: Path) -> None:
        """All records have plugin=Serum."""
        records = scan_serum(serum_path=serum_dir)
        assert all(r.plugin == "Serum" for r in records)

    def test_serum_id_format(self, serum_dir: Path) -> None:
        """IDs start with serum__."""
        records = scan_serum(serum_path=serum_dir)
        assert all(r.id.startswith("serum__") for r in records)

    def test_serum_preset_record_format(self, serum_dir: Path) -> None:
        """Records are PresetRecord instances with required fields."""
        records = scan_serum(serum_path=serum_dir)
        for r in records:
            assert isinstance(r, PresetRecord)
            assert r.name
            assert r.description


# ===========================================================================
# Generic .fxp scanner — synthetic
# ===========================================================================


class TestFxpSynthetic:
    @pytest.fixture
    def fxp_dir(self, tmp_path: Path) -> Path:
        """Create mock VST2 presets structure."""
        plugin_dir = tmp_path / "SomePlugin" / "Bass"
        plugin_dir.mkdir(parents=True)
        (plugin_dir / "Init.fxp").write_bytes(b"\x00" * 50)
        (plugin_dir / "Bank.fxb").write_bytes(b"\x00" * 50)
        return tmp_path

    def test_scan_fxp_generic(self, fxp_dir: Path) -> None:
        """Finds .fxp and .fxb files."""
        records = scan_fxp(search_paths=[fxp_dir])
        assert len(records) == 2

    def test_fxp_plugin_from_dir(self, fxp_dir: Path) -> None:
        """Plugin name derived from directory."""
        records = scan_fxp(search_paths=[fxp_dir])
        assert all(r.plugin == "SomePlugin" for r in records)

    def test_fxp_category_from_path(self, fxp_dir: Path) -> None:
        """Category guessed from path."""
        records = scan_fxp(search_paths=[fxp_dir])
        assert any(r.category == "bass" for r in records)


# ===========================================================================
# VST3 .vstpreset scanner — synthetic
# ===========================================================================


class TestVstpresetSynthetic:
    @pytest.fixture
    def vst3_dir(self, tmp_path: Path) -> Path:
        """Create mock VST3 presets structure."""
        pa = tmp_path / "Plugin Alliance" / "bx_console" / "Lead"
        pa.mkdir(parents=True)
        (pa / "Clean Lead.vstpreset").write_bytes(b"\x00" * 50)
        (pa / "Dirty Lead.vstpreset").write_bytes(b"\x00" * 50)
        return tmp_path

    def test_scan_vstpreset(self, vst3_dir: Path) -> None:
        """Finds .vstpreset files."""
        records = scan_vstpreset(search_path=vst3_dir)
        assert len(records) == 2

    def test_vstpreset_vendor(self, vst3_dir: Path) -> None:
        """Vendor extracted from path."""
        records = scan_vstpreset(search_path=vst3_dir)
        assert all("Plugin Alliance" in r.library for r in records)

    def test_vstpreset_format(self, vst3_dir: Path) -> None:
        """Records have proper format."""
        records = scan_vstpreset(search_path=vst3_dir)
        for r in records:
            assert isinstance(r, PresetRecord)
            assert r.name
            assert r.plugin


# ===========================================================================
# Ableton native scanner — synthetic
# ===========================================================================


class TestAbletonNativeSynthetic:
    @pytest.fixture
    def ableton_dir(self, tmp_path: Path) -> Path:
        """Create mock Ableton User Library."""
        wavetable = tmp_path / "Wavetable" / "Pads"
        wavetable.mkdir(parents=True)
        (wavetable / "Cosmic Pad.adv").write_bytes(b"\x00" * 50)
        drift = tmp_path / "Drift" / "Bass"
        drift.mkdir(parents=True)
        (drift / "Warm Bass.adg").write_bytes(b"\x00" * 50)
        return tmp_path

    def test_scan_ableton_native(self, ableton_dir: Path) -> None:
        """Finds .adv and .adg files."""
        records = scan_ableton_native(user_library=ableton_dir)
        assert len(records) == 2

    def test_ableton_device_in_plugin(self, ableton_dir: Path) -> None:
        """Plugin includes device name."""
        records = scan_ableton_native(user_library=ableton_dir)
        plugins = {r.plugin for r in records}
        assert "Ableton Wavetable" in plugins
        assert "Ableton Drift" in plugins

    def test_ableton_category(self, ableton_dir: Path) -> None:
        """Category from folder name."""
        records = scan_ableton_native(user_library=ableton_dir)
        by_name = {r.name: r for r in records}
        assert by_name["Cosmic Pad"].category == "pad"
        assert by_name["Warm Bass"].category == "bass"


# ===========================================================================
# Unified format across all scanners
# ===========================================================================


class TestUnifiedFormat:
    def test_all_scanners_unified_format(self, tmp_path: Path) -> None:
        """All scanners return PresetRecord with same fields."""
        # Serum
        serum = tmp_path / "serum" / "Presets" / "Bass"
        serum.mkdir(parents=True)
        (serum / "Test.fxp").write_bytes(b"\x00")
        serum_records = scan_serum(serum_path=tmp_path / "serum")

        # FXP
        fxp = tmp_path / "fxp" / "Plugin"
        fxp.mkdir(parents=True)
        (fxp / "Test.fxp").write_bytes(b"\x00")
        fxp_records = scan_fxp(search_paths=[tmp_path / "fxp"])

        # VST3
        vst3 = tmp_path / "vst3" / "Vendor" / "Plugin"
        vst3.mkdir(parents=True)
        (vst3 / "Test.vstpreset").write_bytes(b"\x00")
        vst3_records = scan_vstpreset(search_path=tmp_path / "vst3")

        # Ableton
        abl = tmp_path / "abl" / "Device"
        abl.mkdir(parents=True)
        (abl / "Test.adv").write_bytes(b"\x00")
        abl_records = scan_ableton_native(user_library=tmp_path / "abl")

        all_records = serum_records + fxp_records + vst3_records + abl_records
        assert len(all_records) == 4

        for r in all_records:
            assert isinstance(r, PresetRecord)
            assert r.id
            assert r.name
            assert r.plugin
            assert r.description
            # to_metadata returns non-empty dict
            meta = r.to_metadata()
            assert "name" in meta
            assert "plugin" in meta


# ===========================================================================
# Real file tests
# ===========================================================================


@pytest.mark.skipif(not HAS_SERUM, reason="Serum presets not found")
class TestSerumReal:
    def test_scan_serum_real(self) -> None:
        """Real Serum scan finds presets."""
        records = scan_serum(serum_path=SERUM_PATH)
        assert len(records) >= 100

    def test_serum_categories_diverse(self) -> None:
        """Multiple categories found."""
        records = scan_serum(serum_path=SERUM_PATH)
        categories = {r.category for r in records}
        assert "bass" in categories
        assert "lead" in categories

    def test_serum_record_format(self) -> None:
        """Real records have proper format."""
        records = scan_serum(serum_path=SERUM_PATH)
        for r in records[:20]:
            assert r.plugin == "Serum"
            assert r.id.startswith("serum__")
            assert r.description


@pytest.mark.skipif(not HAS_VST3, reason="VST3 presets not found")
class TestVst3Real:
    def test_scan_vstpreset_real(self) -> None:
        """Real VST3 scan finds presets."""
        records = scan_vstpreset(search_path=VST3_PATH)
        assert len(records) >= 1
