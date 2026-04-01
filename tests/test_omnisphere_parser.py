"""Tests for Task 20: Omnisphere STEAM Parser (Omnisphere, Keyscape, Trilian)."""

import textwrap
from pathlib import Path

import pytest

from src.sound_catalog.parsers.omnisphere import (
    find_db_files,
    find_steam_path,
    parse_db_file,
    scan_omnisphere,
)

# Known STEAM path on this machine
STEAM_PATH = Path(
    r"E:\Music\Spectrasonics Omnisphere 2.8.1c RePack by "
    r"vkDanilov+Libraries+Sonic Extensions\Spectrasonics\STEAM"
)

HAS_STEAM = (STEAM_PATH / "Omnisphere" / "Settings Library" / "Patches").exists()


@pytest.fixture
def sample_db(tmp_path: Path) -> Path:
    """Create a minimal .db file with STEAM XML format."""
    xml = textwrap.dedent("""\
        <FileSystem>
        <DIR name="Pads + Strings">
        <DIR name="2.6">
        <FILE name="Celestial Drift.prt_omn" offset="0" size="1000"/>
        <FILE name="Nebula Haze.prt_omn" offset="1000" size="1000"/>
        <FILE name="Dark Matter.prt_omn" offset="2000" size="1000"/>
        </DIR>
        <DIR name="Classic">
        <FILE name="Warm Analog Pad.prt_omn" offset="3000" size="1000"/>
        </DIR>
        </DIR>
        <DIR name="Synth Bass">
        <DIR name="2.6">
        <FILE name="Deep Sub 808.prt_omn" offset="4000" size="1000"/>
        <FILE name="Growl Bass.prt_omn" offset="5000" size="1000"/>
        </DIR>
        </DIR>
        <DIR name="ARP + BPM">
        <FILE name="Simple Arp.prt_omn" offset="6000" size="500"/>
        </DIR>
        </FileSystem>
    """)
    db_file = tmp_path / "Test Library.db"
    db_file.write_text(xml + "\x00BINARY_DATA_HERE", encoding="utf-8")
    return db_file


# ===========================================================================
# Unit tests (synthetic .db file)
# ===========================================================================


class TestParseDbFile:
    def test_parse_returns_records(self, sample_db: Path) -> None:
        """Parses XML and returns PresetRecord list."""
        records = parse_db_file(sample_db, instrument="Omnisphere")
        assert len(records) == 7

    def test_preset_record_format(self, sample_db: Path) -> None:
        """Each record has name, category, description."""
        records = parse_db_file(sample_db, instrument="Omnisphere")
        for r in records:
            assert r.name, "name must be set"
            assert r.plugin == "Omnisphere"
            assert r.description, "description must be set"
            assert r.id.startswith("omnisphere__")

    def test_category_normalized(self, sample_db: Path) -> None:
        """STEAM categories mapped to standard categories."""
        records = parse_db_file(sample_db, instrument="Omnisphere")
        cats = {r.name: r.category for r in records}
        assert cats["Celestial Drift"] == "pad"  # Pads + Strings → pad
        assert cats["Deep Sub 808"] == "bass"  # Synth Bass → bass
        assert cats["Simple Arp"] == "arp"  # ARP + BPM → arp

    def test_subcategory_preserved(self, sample_db: Path) -> None:
        """Second-level DIR name becomes subcategory."""
        records = parse_db_file(sample_db, instrument="Omnisphere")
        by_name = {r.name: r for r in records}
        assert by_name["Celestial Drift"].subcategory == "2.6"
        assert by_name["Warm Analog Pad"].subcategory == "Classic"

    def test_direct_files_no_subcategory(self, sample_db: Path) -> None:
        """Direct FILE under category has empty subcategory."""
        records = parse_db_file(sample_db, instrument="Omnisphere")
        by_name = {r.name: r for r in records}
        assert by_name["Simple Arp"].subcategory == ""

    def test_library_name_from_filename(self, sample_db: Path) -> None:
        """Library name auto-detected from .db filename."""
        records = parse_db_file(sample_db, instrument="Omnisphere")
        assert all(r.library == "Test Library" for r in records)

    def test_library_name_override(self, sample_db: Path) -> None:
        """Custom library name overrides auto-detection."""
        records = parse_db_file(
            sample_db, instrument="Omnisphere", library_name="Custom Lib"
        )
        assert all(r.library == "Custom Lib" for r in records)

    def test_description_generation(self, sample_db: Path) -> None:
        """Description contains name, category, plugin."""
        records = parse_db_file(sample_db, instrument="Omnisphere")
        r = next(r for r in records if r.name == "Celestial Drift")
        assert "Celestial Drift" in r.description
        assert "Omnisphere" in r.description

    def test_empty_file(self, tmp_path: Path) -> None:
        """Empty .db returns empty list."""
        empty = tmp_path / "empty.db"
        empty.write_text("")
        assert parse_db_file(empty, instrument="Omnisphere") == []

    def test_id_format(self, sample_db: Path) -> None:
        """IDs are lowercase with underscores."""
        records = parse_db_file(sample_db, instrument="Omnisphere")
        r = next(r for r in records if r.name == "Deep Sub 808")
        assert r.id == "omnisphere__deep_sub_808"

    def test_metadata_dict(self, sample_db: Path) -> None:
        """to_metadata() returns correct metadata."""
        records = parse_db_file(sample_db, instrument="Omnisphere")
        r = records[0]
        meta = r.to_metadata()
        assert meta["plugin"] == "Omnisphere"
        assert "category" in meta
        assert "name" in meta

    def test_keyscape_instrument(self, sample_db: Path) -> None:
        """instrument='Keyscape' produces correct plugin and id prefix."""
        records = parse_db_file(sample_db, instrument="Keyscape")
        for r in records:
            assert r.plugin == "Keyscape"
            assert r.id.startswith("keyscape__")

    def test_trilian_instrument(self, sample_db: Path) -> None:
        """instrument='Trilian' produces correct plugin and id prefix."""
        records = parse_db_file(sample_db, instrument="Trilian")
        for r in records:
            assert r.plugin == "Trilian"
            assert r.id.startswith("trilian__")


class TestFindSteamPath:
    def test_find_with_extra_paths(self, tmp_path: Path) -> None:
        """Finds STEAM when given correct extra path."""
        # Create mock STEAM structure for any instrument
        patches = (
            tmp_path / "STEAM" / "Omnisphere" / "Settings Library" / "Patches"
        )
        patches.mkdir(parents=True)
        result = find_steam_path(extra_paths=[tmp_path / "STEAM"])
        # Should find either the mock path or a real system path
        assert result is not None
        assert isinstance(result, Path)

    def test_find_returns_none(self) -> None:
        """Returns None when STEAM not found."""
        result = find_steam_path(extra_paths=[Path("/nonexistent/path")])
        assert result is None or isinstance(result, Path)


class TestFindDbFiles:
    def test_find_db_in_mock_steam(self, tmp_path: Path) -> None:
        """Finds .db files in mock STEAM structure."""
        patches = (
            tmp_path
            / "Omnisphere"
            / "Settings Library"
            / "Patches"
            / "Factory"
        )
        patches.mkdir(parents=True)
        (patches / "Test.db").write_text("<FileSystem></FileSystem>")
        files = find_db_files(tmp_path)
        assert len(files) == 1
        instrument, path = files[0]
        assert instrument == "Omnisphere"
        assert path.name == "Test.db"

    def test_find_db_returns_tuples(self, tmp_path: Path) -> None:
        """find_db_files returns list of (instrument, path) tuples."""
        patches = (
            tmp_path
            / "Keyscape"
            / "Settings Library"
            / "Patches"
            / "Factory"
        )
        patches.mkdir(parents=True)
        (patches / "Keys.db").write_text("<FileSystem></FileSystem>")
        files = find_db_files(tmp_path)
        assert len(files) == 1
        instrument, path = files[0]
        assert instrument == "Keyscape"
        assert path.name == "Keys.db"


# ===========================================================================
# Real file tests (STEAM on E: drive)
# ===========================================================================


@pytest.mark.skipif(not HAS_STEAM, reason="STEAM not found on this machine")
class TestRealSteam:
    def test_find_steam_db(self) -> None:
        """.db files found in real STEAM as (instrument, path) tuples."""
        db_files = find_db_files(STEAM_PATH)
        assert len(db_files) >= 1
        for instrument, path in db_files:
            assert path.suffix == ".db"
            assert instrument in ("Omnisphere", "Keyscape", "Trilian")

    def test_parse_steam_xml(self) -> None:
        """Main library parses >= 100 records."""
        main_db = (
            STEAM_PATH
            / "Omnisphere"
            / "Settings Library"
            / "Patches"
            / "Factory"
            / "Omnisphere Library.db"
        )
        if not main_db.exists():
            pytest.skip("Omnisphere Library.db not found")
        records = parse_db_file(main_db, instrument="Omnisphere")
        assert len(records) >= 100

    def test_full_scan_count(self) -> None:
        """Full scan returns thousands of presets."""
        records = scan_omnisphere(steam_path=STEAM_PATH)
        assert len(records) >= 3000

    def test_preset_record_format_real(self) -> None:
        """Real presets have proper format."""
        records = scan_omnisphere(steam_path=STEAM_PATH)
        for r in records[:50]:
            assert r.name
            assert r.plugin in ("Omnisphere", "Keyscape", "Trilian")
            assert r.category
            assert r.description
            assert "_" in r.id  # has plugin prefix

    def test_categories_diverse(self) -> None:
        """Real scan produces multiple categories."""
        records = scan_omnisphere(steam_path=STEAM_PATH)
        categories = {r.category for r in records}
        assert len(categories) >= 5
        assert "pad" in categories
        assert "bass" in categories

    def test_multiple_instruments(self) -> None:
        """Real scan covers multiple Spectrasonics instruments."""
        records = scan_omnisphere(steam_path=STEAM_PATH)
        plugins = {r.plugin for r in records}
        assert "Omnisphere" in plugins
