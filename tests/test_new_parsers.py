"""Tests for new preset parsers: NKS, u-he, FabFilter, Eventide,
XML presets (Output, Melda, iZotope, oeksound), kiloHearts, remaining, plugin_db_fallback.

Each parser is tested with synthetic data (mock files/dirs) to verify:
- Correct record count
- PresetRecord format (id, name, plugin, category, description)
- Category inference
- Empty/missing dir handling
"""

import json
import sqlite3
from pathlib import Path

import pytest

from src.sound_catalog.parsers.eventide import scan_eventide
from src.sound_catalog.parsers.fabfilter import scan_fabfilter
from src.sound_catalog.parsers.kilohearts import scan_kilohearts
from src.sound_catalog.parsers.nks import (
    _nks_types_to_category,
    find_nks_presets,
    scan_nks,
)
from src.sound_catalog.parsers.plugin_db_fallback import scan_plugin_db
from src.sound_catalog.parsers.remaining import (
    scan_alchemy,
    scan_ana2,
    scan_bias,
    scan_curve2,
    scan_guitar_rig,
    scan_labs,
    scan_softube,
    scan_soundtoys,
    scan_sublab,
    scan_valhalla,
    scan_xo,
)
from src.sound_catalog.parsers.uhe import (
    _guess_category_from_name,
    _parse_h2p_header,
    scan_uhe,
)
from src.sound_catalog.parsers.xml_presets import (
    scan_izotope,
    scan_melda,
    scan_oeksound,
    scan_output,
)
from src.sound_catalog.preset_record import PresetRecord


class TestNksParser:
    @pytest.fixture
    def mock_nks_dir(self, tmp_path: Path) -> Path:
        """Create mock Arturia NKS directory structure."""
        plugin_dir = (
            tmp_path
            / "Analog Lab V"
            / "Third Party"
            / "Native Instruments"
            / "presets"
        )
        plugin_dir.mkdir(parents=True)
        # Create minimal .nksf files (just binary placeholders)
        for name in ["Warm Pad", "Deep Bass", "Bright Lead"]:
            (plugin_dir / f"{name}.nksf").write_bytes(b"\x00" * 64)
        return tmp_path

    def test_find_nks_presets(self, mock_nks_dir: Path) -> None:
        results = find_nks_presets([mock_nks_dir])
        assert len(results) == 3
        assert all(inst == "Analog Lab V" for inst, _ in results)

    def test_scan_nks_returns_records(self, mock_nks_dir: Path) -> None:
        records = scan_nks([mock_nks_dir], read_metadata=False)
        assert len(records) == 3
        for r in records:
            assert isinstance(r, PresetRecord)
            assert r.plugin == "Analog Lab V"
            assert r.library == "Arturia V Collection"

    def test_scan_nks_empty_dir(self, tmp_path: Path) -> None:
        records = scan_nks([tmp_path], read_metadata=False)
        assert records == []

    def test_nks_types_to_category(self) -> None:
        assert _nks_types_to_category(["Bass"]) == "bass"
        assert _nks_types_to_category(["Pad"]) == "pad"
        assert _nks_types_to_category(["Electric Piano"]) == "keys"
        assert _nks_types_to_category(["unknown_thing"]) == ""

    def test_scan_nks_id_format(self, mock_nks_dir: Path) -> None:
        records = scan_nks([mock_nks_dir], read_metadata=False)
        for r in records:
            assert "__" in r.id
            assert r.id.islower() or "_" in r.id


# ===================================================================
# u-he Parser
# ===================================================================


class TestUheParser:
    @pytest.fixture
    def mock_uhe_dir(self, tmp_path: Path) -> Path:
        """Create mock u-he preset directory."""
        preset_dir = tmp_path / "Diva.data" / "Presets" / "Bass"
        preset_dir.mkdir(parents=True)
        for name in ["Juicy Bass", "Sub Monster"]:
            content = (
                "/*@Meta\n"
                f"Author: 'Test Author'\n"
                f"Description: 'A great {name.lower()} sound'\n"
                "*/\n"
                "// Patch\n"
                "#cm=Diva\n"
            )
            (preset_dir / f"{name}.h2p").write_text(content)
        return tmp_path

    def test_scan_uhe_returns_records(self, mock_uhe_dir: Path) -> None:
        records = scan_uhe([mock_uhe_dir])
        assert len(records) == 2
        for r in records:
            assert isinstance(r, PresetRecord)
            assert r.plugin == "Diva"
            assert r.category == "bass"

    def test_scan_uhe_empty(self, tmp_path: Path) -> None:
        assert scan_uhe([tmp_path]) == []

    def test_parse_h2p_header(self, mock_uhe_dir: Path) -> None:
        h2p = mock_uhe_dir / "Diva.data" / "Presets" / "Bass" / "Juicy Bass.h2p"
        meta = _parse_h2p_header(h2p)
        assert meta["author"] == "Test Author"
        assert "juicy bass" in meta["description"].lower()

    def test_guess_category_from_name(self) -> None:
        assert _guess_category_from_name("Fat Bass") == "bass"
        assert _guess_category_from_name("Lush Pad") == "pad"
        assert _guess_category_from_name("Solo Lead") == "lead"
        assert _guess_category_from_name("Random Name") == ""

    def test_uhe_description_has_author(self, mock_uhe_dir: Path) -> None:
        records = scan_uhe([mock_uhe_dir])
        for r in records:
            assert "Test Author" in r.description


# ===================================================================
# FabFilter Parser
# ===================================================================


class TestFabfilterParser:
    @pytest.fixture
    def mock_ff_dir(self, tmp_path: Path) -> Path:
        """Create mock FabFilter preset directory."""
        proq = tmp_path / "FabFilter Pro-Q 3" / "Vocals"
        proq.mkdir(parents=True)
        for name in ["Vocal Bright", "Vocal Cut Mud", "De-Harsh"]:
            (proq / f"{name}.ffp").write_bytes(b"\x00" * 32)
        saturn = tmp_path / "FabFilter Saturn 2"
        saturn.mkdir(parents=True)
        (saturn / "Warm Tape.ffp").write_bytes(b"\x00" * 32)
        return tmp_path

    def test_scan_fabfilter_returns_records(self, mock_ff_dir: Path) -> None:
        records = scan_fabfilter([mock_ff_dir])
        assert len(records) == 4

    def test_fabfilter_category_from_plugin(self, mock_ff_dir: Path) -> None:
        records = scan_fabfilter([mock_ff_dir])
        proq_records = [r for r in records if "Pro-Q" in r.plugin]
        saturn_records = [r for r in records if "Saturn" in r.plugin]
        assert all(r.category == "eq" for r in proq_records)
        assert all(r.category == "saturation" for r in saturn_records)

    def test_fabfilter_subcategory(self, mock_ff_dir: Path) -> None:
        records = scan_fabfilter([mock_ff_dir])
        proq_records = [r for r in records if "Pro-Q" in r.plugin]
        assert all(r.subcategory == "Vocals" for r in proq_records)
        saturn_records = [r for r in records if "Saturn" in r.plugin]
        assert all(r.subcategory == "" for r in saturn_records)

    def test_fabfilter_empty(self, tmp_path: Path) -> None:
        assert scan_fabfilter([tmp_path]) == []

    def test_fabfilter_library(self, mock_ff_dir: Path) -> None:
        records = scan_fabfilter([mock_ff_dir])
        assert all(r.library == "FabFilter" for r in records)


# ===================================================================
# Eventide Parser
# ===================================================================


class TestEventideParser:
    @pytest.fixture
    def mock_eventide_dir(self, tmp_path: Path) -> Path:
        """Create mock Eventide directory."""
        blackhole = tmp_path / "Blackhole" / "Presets" / "Ambient"
        blackhole.mkdir(parents=True)
        for name in ["Infinite Space", "Dark Matter"]:
            (blackhole / f"{name}.tide").write_text(
                json.dumps({"param1": 0.5}), encoding="utf-8"
            )
        split = tmp_path / "SplitEQ" / "Presets"
        split.mkdir(parents=True)
        (split / "Vocal Focus.tide").write_text("{}", encoding="utf-8")
        return tmp_path

    def test_scan_eventide_returns_records(
        self, mock_eventide_dir: Path
    ) -> None:
        records = scan_eventide([mock_eventide_dir])
        assert len(records) == 3

    def test_eventide_category_mapping(
        self, mock_eventide_dir: Path
    ) -> None:
        records = scan_eventide([mock_eventide_dir])
        bh = [r for r in records if r.plugin == "Blackhole"]
        eq = [r for r in records if r.plugin == "SplitEQ"]
        assert all(r.category == "reverb" for r in bh)
        assert all(r.category == "eq" for r in eq)

    def test_eventide_library(self, mock_eventide_dir: Path) -> None:
        records = scan_eventide([mock_eventide_dir])
        assert all(r.library == "Eventide" for r in records)

    def test_eventide_empty(self, tmp_path: Path) -> None:
        assert scan_eventide([tmp_path]) == []


# ===================================================================
# XML Presets: Output
# ===================================================================


class TestOutputParser:
    @pytest.fixture
    def mock_output_dir(self, tmp_path: Path) -> Path:
        movement = tmp_path / "Movement"
        movement.mkdir()
        for name in ["Pulse", "Wobble"]:
            (movement / f"{name}.xml").write_text("<preset/>")
        thermal = tmp_path / "Thermal"
        thermal.mkdir()
        (thermal / "Crunch.xml").write_text("<preset/>")
        return tmp_path

    def test_scan_output_returns_records(
        self, mock_output_dir: Path
    ) -> None:
        records = scan_output(mock_output_dir)
        assert len(records) == 3

    def test_output_category(self, mock_output_dir: Path) -> None:
        records = scan_output(mock_output_dir)
        mv = [r for r in records if "Movement" in r.plugin]
        th = [r for r in records if "Thermal" in r.plugin]
        assert all(r.category == "fx" for r in mv)
        assert all(r.category == "distortion" for r in th)

    def test_output_empty(self, tmp_path: Path) -> None:
        assert scan_output(tmp_path) == []


# ===================================================================
# XML Presets: Melda
# ===================================================================
class TestMeldaParser:
    @pytest.fixture
    def mock_melda_dir(self, tmp_path: Path) -> Path:
        plugin = tmp_path / "MAutoDynamicEq"
        plugin.mkdir()
        (plugin / "Default.xml").write_text("<preset/>")
        (plugin / "Heavy Cut.xml").write_text("<preset/>")
        return tmp_path

    def test_scan_melda_returns_records(
        self, mock_melda_dir: Path
    ) -> None:
        records = scan_melda([mock_melda_dir])
        assert len(records) == 2

    def test_melda_plugin_from_folder(
        self, mock_melda_dir: Path
    ) -> None:
        records = scan_melda([mock_melda_dir])
        assert all(r.plugin == "MAutoDynamicEq" for r in records)

    def test_melda_empty(self, tmp_path: Path) -> None:
        assert scan_melda([tmp_path]) == []


# ===================================================================
# XML Presets: iZotope
# ===================================================================
class TestIzotopeParser:
    @pytest.fixture
    def mock_izotope_dir(self, tmp_path: Path) -> Path:
        ozone = tmp_path / "Ozone 10"
        ozone.mkdir()
        (ozone / "Master Loud.xml").write_text("<preset/>")
        nectar = tmp_path / "Nectar 3"
        nectar.mkdir()
        (nectar / "Vocal Polish.xml").write_text("<preset/>")
        return tmp_path

    def test_scan_izotope_returns_records(
        self, mock_izotope_dir: Path
    ) -> None:
        records = scan_izotope(mock_izotope_dir)
        assert len(records) == 2

    def test_izotope_category_mapping(
        self, mock_izotope_dir: Path
    ) -> None:
        records = scan_izotope(mock_izotope_dir)
        oz = [r for r in records if "Ozone" in r.plugin]
        nc = [r for r in records if "Nectar" in r.plugin]
        assert all(r.category == "mastering" for r in oz)
        assert all(r.category == "vocal" for r in nc)


# ===================================================================
# XML Presets: oeksound
# ===================================================================
class TestOeksoundParser:
    @pytest.fixture
    def mock_oeksound_dir(self, tmp_path: Path) -> Path:
        soothe = tmp_path / "soothe2"
        soothe.mkdir()
        (soothe / "Vocal Smooth.preset").write_text("<preset/>")
        (soothe / "Master Polish.preset").write_text("<preset/>")
        return tmp_path

    def test_scan_oeksound_returns_records(
        self, mock_oeksound_dir: Path
    ) -> None:
        records = scan_oeksound(mock_oeksound_dir)
        assert len(records) == 2

    def test_oeksound_soothe_category(
        self, mock_oeksound_dir: Path
    ) -> None:
        records = scan_oeksound(mock_oeksound_dir)
        assert all(r.category == "eq" for r in records)

    def test_oeksound_empty(self, tmp_path: Path) -> None:
        assert scan_oeksound(tmp_path) == []


# ===================================================================
# kiloHearts Parser
# ===================================================================


class TestKiloheartsParser:
    @pytest.fixture
    def mock_kh_dir(self, tmp_path: Path) -> Path:
        presets = tmp_path / "Phase Plant" / "Presets" / "Bass"
        presets.mkdir(parents=True)
        for name in ["Sub Monster", "Growl Bass"]:
            (presets / f"{name}.phaseplant").write_bytes(b"\x00" * 16)
        pads = tmp_path / "Phase Plant" / "Presets" / "Pads"
        pads.mkdir(parents=True)
        (pads / "Lush Pad.phaseplant").write_bytes(b"\x00" * 16)
        return tmp_path

    def test_scan_kilohearts_returns_records(
        self, mock_kh_dir: Path
    ) -> None:
        records = scan_kilohearts([mock_kh_dir])
        assert len(records) == 3

    def test_kilohearts_category_guess(
        self, mock_kh_dir: Path
    ) -> None:
        records = scan_kilohearts([mock_kh_dir])
        by_name = {r.name: r for r in records}
        assert by_name["Sub Monster"].category == "bass"
        assert by_name["Lush Pad"].category == "pad"

    def test_kilohearts_plugin_name(self, mock_kh_dir: Path) -> None:
        records = scan_kilohearts([mock_kh_dir])
        assert all(r.plugin == "Phase Plant" for r in records)

    def test_kilohearts_empty(self, tmp_path: Path) -> None:
        assert scan_kilohearts([tmp_path]) == []


# ===================================================================
# ANA 2 Parser
# ===================================================================


class TestAna2Parser:
    @pytest.fixture
    def mock_ana2_dir(self, tmp_path: Path) -> Path:
        bass = tmp_path / "Sound Presets" / "Factory" / "ANA 2 Factory" / "Bass"
        bass.mkdir(parents=True)
        (bass / "Fat Sub.SndPr").write_bytes(b"\x00" * 16)
        (bass / "Growl Bass.SndPr").write_bytes(b"\x00" * 16)
        pads = tmp_path / "Sound Presets" / "Factory" / "ANA 2 Factory" / "Pads"
        pads.mkdir(parents=True)
        (pads / "Warm Pad.SndPr").write_bytes(b"\x00" * 16)
        arp = tmp_path / "Arp Presets" / "Chords"
        arp.mkdir(parents=True)
        (arp / "Swing Chord.xml").write_text("<preset/>")
        return tmp_path

    def test_scan_ana2_returns_records(self, mock_ana2_dir: Path) -> None:
        records = scan_ana2([mock_ana2_dir])
        assert len(records) == 4

    def test_ana2_plugin_name(self, mock_ana2_dir: Path) -> None:
        records = scan_ana2([mock_ana2_dir])
        assert all(r.plugin == "ANA 2" for r in records)

    def test_ana2_category_from_folder(self, mock_ana2_dir: Path) -> None:
        records = scan_ana2([mock_ana2_dir])
        by_name = {r.name: r for r in records}
        assert by_name["Fat Sub"].category == "bass"
        assert by_name["Warm Pad"].category == "pad"

    def test_ana2_empty(self, tmp_path: Path) -> None:
        assert scan_ana2([tmp_path]) == []

    def test_ana2_library(self, mock_ana2_dir: Path) -> None:
        records = scan_ana2([mock_ana2_dir])
        assert all(r.library == "Sonic Academy" for r in records)


# ===================================================================
# Curve 2 Parser (SQLite)
# ===================================================================


class TestCurve2Parser:
    @pytest.fixture
    def mock_curve2_dir(self, tmp_path: Path) -> Path:
        presets_dir = tmp_path / "presets"
        presets_dir.mkdir()
        db_path = presets_dir / "presets.db"
        conn = sqlite3.connect(str(db_path))
        conn.execute(
            "CREATE TABLE presets_4 ("
            "hash TEXT, name TEXT, author TEXT, community_tag TEXT)"
        )
        conn.executemany(
            "INSERT INTO presets_4 (hash, name, author, community_tag) "
            "VALUES (?, ?, ?, ?)",
            [
                ("abc", "Crush", "JF", "bass"),
                ("def", "Sawslide", "EdT", "lead"),
                ("ghi", "Warm Vibes", "CG", "pad"),
            ],
        )
        conn.commit()
        conn.close()
        return tmp_path

    def test_scan_curve2_returns_records(self, mock_curve2_dir: Path) -> None:
        records = scan_curve2([mock_curve2_dir])
        assert len(records) == 3

    def test_curve2_plugin_name(self, mock_curve2_dir: Path) -> None:
        records = scan_curve2([mock_curve2_dir])
        assert all(r.plugin == "Curve 2" for r in records)

    def test_curve2_category_from_tag(self, mock_curve2_dir: Path) -> None:
        records = scan_curve2([mock_curve2_dir])
        by_name = {r.name: r for r in records}
        assert by_name["Crush"].category == "bass"
        assert by_name["Sawslide"].category == "lead"
        assert by_name["Warm Vibes"].category == "pad"

    def test_curve2_has_author_in_description(
        self, mock_curve2_dir: Path
    ) -> None:
        records = scan_curve2([mock_curve2_dir])
        for r in records:
            assert "by " in r.description

    def test_curve2_empty(self, tmp_path: Path) -> None:
        assert scan_curve2([tmp_path]) == []


# ===================================================================
# Remaining: BIAS
# ===================================================================


class TestBiasParser:
    @pytest.fixture
    def mock_bias_dir(self, tmp_path: Path) -> Path:
        """Search path must contain 'BIAS FX' for plugin detection."""
        bias_root = tmp_path / "BIAS FX 2 Elite"
        presets = bias_root / "Presets"
        presets.mkdir(parents=True)
        (presets / "Clean Tone.json").write_text(
            json.dumps({"name": "Clean Tone"}), encoding="utf-8"
        )
        (presets / "Heavy Drive.json").write_text(
            json.dumps({"name": "Heavy Drive"}), encoding="utf-8"
        )
        return bias_root

    def test_scan_bias_returns_records(self, mock_bias_dir: Path) -> None:
        records = scan_bias([mock_bias_dir])
        assert len(records) == 2

    def test_bias_plugin_detection(self, mock_bias_dir: Path) -> None:
        records = scan_bias([mock_bias_dir])
        assert all(r.plugin == "BIAS FX 2" for r in records)

    def test_bias_name_from_json(self, mock_bias_dir: Path) -> None:
        records = scan_bias([mock_bias_dir])
        names = {r.name for r in records}
        assert "Clean Tone" in names

    def test_bias_empty(self, tmp_path: Path) -> None:
        assert scan_bias([tmp_path]) == []


# ===================================================================
# Remaining: LABS
# ===================================================================
class TestLabsParser:
    @pytest.fixture
    def mock_labs_dir(self, tmp_path: Path) -> Path:
        labs = tmp_path / "LABS - Strings"
        labs.mkdir(parents=True)
        (labs / "Soft Strings.zpreset").write_bytes(b"\x00" * 8)
        (labs / "Violin Solo.zpreset").write_bytes(b"\x00" * 8)
        drums = tmp_path / "LABS - Drums"
        drums.mkdir(parents=True)
        (drums / "Drum Kit.zpreset").write_bytes(b"\x00" * 8)
        return tmp_path

    def test_scan_labs_returns_records(self, mock_labs_dir: Path) -> None:
        records = scan_labs([mock_labs_dir])
        assert len(records) == 3

    def test_labs_plugin(self, mock_labs_dir: Path) -> None:
        records = scan_labs([mock_labs_dir])
        assert all(r.plugin == "LABS" for r in records)

    def test_labs_category_guess(self, mock_labs_dir: Path) -> None:
        records = scan_labs([mock_labs_dir])
        by_name = {r.name: r for r in records}
        assert by_name["Violin Solo"].category == "pad"
        assert by_name["Drum Kit"].category == "drums"

    def test_labs_empty(self, tmp_path: Path) -> None:
        assert scan_labs([tmp_path]) == []


# ===================================================================
# Remaining: Alchemy
# ===================================================================
class TestAlchemyParser:
    @pytest.fixture
    def mock_alchemy_dir(self, tmp_path: Path) -> Path:
        pads = tmp_path / "Presets" / "Pads"
        pads.mkdir(parents=True)
        (pads / "Space Pad.fxb").write_bytes(b"\x00" * 16)
        bass = tmp_path / "Presets" / "Bass"
        bass.mkdir(parents=True)
        (bass / "Deep Sub.acp").write_bytes(b"\x00" * 16)
        return tmp_path

    def test_scan_alchemy_returns_records(
        self, mock_alchemy_dir: Path
    ) -> None:
        records = scan_alchemy([mock_alchemy_dir])
        assert len(records) == 2

    def test_alchemy_category_from_folder(
        self, mock_alchemy_dir: Path
    ) -> None:
        records = scan_alchemy([mock_alchemy_dir])
        by_name = {r.name: r for r in records}
        assert by_name["Space Pad"].category == "pad"
        assert by_name["Deep Sub"].category == "bass"

    def test_alchemy_empty(self, tmp_path: Path) -> None:
        assert scan_alchemy([tmp_path]) == []


# ===================================================================
# Plugin DB Fallback
# ===================================================================


class TestPluginDbFallback:
    @pytest.fixture
    def mock_db(self, tmp_path: Path) -> Path:
        db_path = tmp_path / "test_plugins.sqlite"
        conn = sqlite3.connect(str(db_path))
        conn.execute(
            "CREATE TABLE plugins ("
            "name TEXT, vendor TEXT, category TEXT, subcategory TEXT)"
        )
        conn.executemany(
            "INSERT INTO plugins VALUES (?, ?, ?, ?)",
            [
                ("Valhalla VintageVerb", "Valhalla DSP", "Effect", "reverb"),
                ("Valhalla VintageVerb", "Valhalla DSP", "Effect", "reverb"),
                ("Soundtoys Decapitator", "Soundtoys", "Effect", "saturation"),
                ("Serum", "Xfer Records", "Instrument", "synth"),
            ],
        )
        conn.commit()
        conn.close()
        return db_path

    def test_scan_plugin_db_returns_records(self, mock_db: Path) -> None:
        records = scan_plugin_db(mock_db)
        assert len(records) == 3  # deduped VintageVerb

    def test_plugin_db_deduplication(self, mock_db: Path) -> None:
        records = scan_plugin_db(mock_db)
        names = [r.name for r in records]
        assert names.count("Valhalla VintageVerb") == 1

    def test_plugin_db_category_mapping(self, mock_db: Path) -> None:
        records = scan_plugin_db(mock_db)
        by_name = {r.name: r for r in records}
        assert by_name["Valhalla VintageVerb"].category == "reverb"
        assert by_name["Soundtoys Decapitator"].category == "saturation"
        assert by_name["Serum"].category == "lead"  # instrument synth → lead

    def test_plugin_db_exclude(self, mock_db: Path) -> None:
        records = scan_plugin_db(mock_db, exclude_plugins={"Serum"})
        names = {r.name for r in records}
        assert "Serum" not in names
        assert len(records) == 2

    def test_plugin_db_missing_file(self, tmp_path: Path) -> None:
        records = scan_plugin_db(tmp_path / "nonexistent.sqlite")
        assert records == []

    def test_plugin_db_id_format(self, mock_db: Path) -> None:
        records = scan_plugin_db(mock_db)
        for r in records:
            assert r.id.startswith("plugin__")


# ===================================================================
# Guitar Rig 7 Parser (.ngrr / .ngrc)
# ===================================================================


class TestGuitarRigParser:
    @pytest.fixture
    def mock_gr_dir(self, tmp_path: Path) -> Path:
        """Mock Guitar Rig 7 directory."""
        gr = tmp_path / "Guitar Rig 7"
        # Rack presets
        rack = gr / "Rack Presets"
        rack.mkdir(parents=True)
        (rack / "Clean Tone.ngrr").write_bytes(b"\x00" * 16)
        (rack / "Heavy Metal.ngrr").write_bytes(b"\x00" * 16)
        le = rack / "LE" / "Factory Selection"
        le.mkdir(parents=True)
        (le / "Basic Clean.ngrr").write_bytes(b"\x00" * 16)
        # Component presets
        comp = gr / "Component Presets" / "Dirt"
        comp.mkdir(parents=True)
        (comp / "Dirt Factory.ngrc").write_bytes(b"\x00" * 16)
        (comp / "Dirt Drums.ngrc").write_bytes(b"\x00" * 16)
        return gr

    def test_scan_returns_records(self, mock_gr_dir: Path) -> None:
        records = scan_guitar_rig([mock_gr_dir])
        assert len(records) == 5

    def test_plugin_name(self, mock_gr_dir: Path) -> None:
        records = scan_guitar_rig([mock_gr_dir])
        assert all(r.plugin == "Guitar Rig 7" for r in records)

    def test_rack_presets_found(self, mock_gr_dir: Path) -> None:
        records = scan_guitar_rig([mock_gr_dir])
        names = {r.name for r in records}
        assert "Clean Tone" in names
        assert "Heavy Metal" in names

    def test_le_subcategory(self, mock_gr_dir: Path) -> None:
        records = scan_guitar_rig([mock_gr_dir])
        by_name = {r.name: r for r in records}
        assert by_name["Basic Clean"].subcategory == "LE"
        assert by_name["Clean Tone"].subcategory == ""

    def test_component_subcategory(self, mock_gr_dir: Path) -> None:
        records = scan_guitar_rig([mock_gr_dir])
        by_name = {r.name: r for r in records}
        assert by_name["Dirt Factory"].subcategory == "Dirt"

    def test_empty(self, tmp_path: Path) -> None:
        assert scan_guitar_rig([tmp_path]) == []


# ===================================================================
# SubLab Parser (.arcl patches)
# ===================================================================


class TestSubLabParser:
    @pytest.fixture
    def mock_sublab_dir(self, tmp_path: Path) -> Path:
        patches = tmp_path / "Patches" / "Pure Subs"
        patches.mkdir(parents=True)
        (patches / "Classic Drive.arcl").write_bytes(b"\x00" * 16)
        (patches / "Low Harmonics.arcl").write_bytes(b"\x00" * 16)
        hits = tmp_path / "Patches" / "Hits DNA Vol 1"
        hits.mkdir(parents=True)
        (hits / "God's Plan.arcl").write_bytes(b"\x00" * 16)
        return tmp_path

    def test_scan_returns_records(self, mock_sublab_dir: Path) -> None:
        records = scan_sublab([mock_sublab_dir])
        assert len(records) == 3

    def test_plugin_name(self, mock_sublab_dir: Path) -> None:
        records = scan_sublab([mock_sublab_dir])
        assert all(r.plugin == "SubLab" for r in records)

    def test_category_is_bass(self, mock_sublab_dir: Path) -> None:
        records = scan_sublab([mock_sublab_dir])
        assert all(r.category == "bass" for r in records)

    def test_bank_subcategory(self, mock_sublab_dir: Path) -> None:
        records = scan_sublab([mock_sublab_dir])
        by_name = {r.name: r for r in records}
        assert by_name["Classic Drive"].subcategory == "Pure Subs"
        assert by_name["God's Plan"].subcategory == "Hits DNA Vol 1"

    def test_empty(self, tmp_path: Path) -> None:
        assert scan_sublab([tmp_path]) == []


# ===================================================================
# XO Parser (SQLite samples)
# ===================================================================


class TestXoParser:
    @pytest.fixture
    def mock_xo_dir(self, tmp_path: Path) -> Path:
        db_path = tmp_path / "sample.db"
        conn = sqlite3.connect(str(db_path))
        conn.execute(
            "CREATE TABLE samples ("
            "filename TEXT, category TEXT, product TEXT)"
        )
        conn.executemany(
            "INSERT INTO samples (filename, category, product) VALUES (?, ?, ?)",
            [
                ("Kick_808_Heavy.wav", "Kick", "XOCP0001"),
                ("Snare_Trap_01.wav", "Snare", "XOCP0001"),
                ("HiHat_Closed_02.wav", "HHC", "XOCP0001"),
                ("FX_Riser_01.wav", "FX", "XOCP0001"),
            ],
        )
        conn.commit()
        conn.close()
        return tmp_path

    def test_scan_returns_records(self, mock_xo_dir: Path) -> None:
        records = scan_xo([mock_xo_dir])
        assert len(records) == 4

    def test_plugin_name(self, mock_xo_dir: Path) -> None:
        records = scan_xo([mock_xo_dir])
        assert all(r.plugin == "XO" for r in records)

    def test_category_mapping(self, mock_xo_dir: Path) -> None:
        records = scan_xo([mock_xo_dir])
        by_name = {r.name: r for r in records}
        assert by_name["Kick_808_Heavy"].category == "drums"
        assert by_name["Snare_Trap_01"].category == "drums"
        assert by_name["FX_Riser_01"].category == "fx"

    def test_subcategory_preserves_xo_type(self, mock_xo_dir: Path) -> None:
        records = scan_xo([mock_xo_dir])
        by_name = {r.name: r for r in records}
        assert by_name["Kick_808_Heavy"].subcategory == "Kick"
        assert by_name["HiHat_Closed_02"].subcategory == "HHC"

    def test_empty(self, tmp_path: Path) -> None:
        assert scan_xo([tmp_path]) == []


# ===================================================================
# Valhalla DSP Parser (.vpreset)
# ===================================================================


class TestValhallaParser:
    @pytest.fixture
    def mock_valhalla_dir(self, tmp_path: Path) -> Path:
        delay = tmp_path / "ValhallaDelay" / "Presets" / "Factory" / "ECHOES" / "Vocals"
        delay.mkdir(parents=True)
        (delay / "Vocal Echo.vpreset").write_bytes(b"\x00" * 8)
        verb = tmp_path / "ValhallaVintageVerb" / "Presets" / "Factory" / "Plates"
        verb.mkdir(parents=True)
        (verb / "Dark Plate.vpreset").write_bytes(b"\x00" * 8)
        (verb / "Bright Plate.vpreset").write_bytes(b"\x00" * 8)
        return tmp_path

    def test_scan_returns_records(self, mock_valhalla_dir: Path) -> None:
        records = scan_valhalla([mock_valhalla_dir])
        assert len(records) == 3

    def test_plugin_detection(self, mock_valhalla_dir: Path) -> None:
        records = scan_valhalla([mock_valhalla_dir])
        plugins = {r.plugin for r in records}
        assert "Valhalla Delay" in plugins
        assert "Valhalla VintageVerb" in plugins

    def test_category_mapping(self, mock_valhalla_dir: Path) -> None:
        records = scan_valhalla([mock_valhalla_dir])
        by_name = {r.name: r for r in records}
        assert by_name["Vocal Echo"].category == "delay"
        assert by_name["Dark Plate"].category == "reverb"

    def test_empty(self, tmp_path: Path) -> None:
        assert scan_valhalla([tmp_path]) == []


# ===================================================================
# Soundtoys Parser (.toy)
# ===================================================================


class TestSoundtoysParser:
    @pytest.fixture
    def mock_soundtoys_dir(self, tmp_path: Path) -> Path:
        dec = tmp_path / "Decapitator" / "01 Warm"
        dec.mkdir(parents=True)
        (dec / "Warm Crunch.toy").write_bytes(b"\x00" * 8)
        echo = tmp_path / "EchoBoy" / "01 Standard"
        echo.mkdir(parents=True)
        (echo / "Quarter Delay.toy").write_bytes(b"\x00" * 8)
        (echo / "Slapback.toy").write_bytes(b"\x00" * 8)
        return tmp_path

    def test_scan_returns_records(self, mock_soundtoys_dir: Path) -> None:
        records = scan_soundtoys([mock_soundtoys_dir])
        assert len(records) == 3

    def test_plugin_from_folder(self, mock_soundtoys_dir: Path) -> None:
        records = scan_soundtoys([mock_soundtoys_dir])
        plugins = {r.plugin for r in records}
        assert "Soundtoys Decapitator" in plugins
        assert "Soundtoys EchoBoy" in plugins

    def test_category_mapping(self, mock_soundtoys_dir: Path) -> None:
        records = scan_soundtoys([mock_soundtoys_dir])
        by_name = {r.name: r for r in records}
        assert by_name["Warm Crunch"].category == "saturation"
        assert by_name["Quarter Delay"].category == "delay"

    def test_subcategory(self, mock_soundtoys_dir: Path) -> None:
        records = scan_soundtoys([mock_soundtoys_dir])
        by_name = {r.name: r for r in records}
        assert by_name["Warm Crunch"].subcategory == "01 Warm"

    def test_empty(self, tmp_path: Path) -> None:
        assert scan_soundtoys([tmp_path]) == []


# ===================================================================
# Softube Parser (.softubebundle JSON)
# ===================================================================


class TestSoftubeParser:
    @pytest.fixture
    def mock_softube_dir(self, tmp_path: Path) -> Path:
        bundle = {
            "AssetType": "PresetLibrary",
            "PresetList": [
                {
                    "PresetName": "Bass Smooth",
                    "PluginName": "FET Compressor",
                    "Tags": ["Compression", "Electric Bass"],
                    "Description": "Smooth bass compression.",
                },
                {
                    "PresetName": "Drum Slam",
                    "PluginName": "FET Compressor",
                    "Tags": ["Compression", "Drums", "Punch"],
                    "Description": "Slamming drums.",
                },
            ],
        }
        (tmp_path / "FET Compressor.softubebundle").write_text(
            json.dumps(bundle), encoding="utf-8"
        )
        return tmp_path

    def test_scan_returns_records(self, mock_softube_dir: Path) -> None:
        records = scan_softube([mock_softube_dir])
        assert len(records) == 2

    def test_plugin_name(self, mock_softube_dir: Path) -> None:
        records = scan_softube([mock_softube_dir])
        assert all(r.plugin == "Softube FET Compressor" for r in records)

    def test_category_from_tags(self, mock_softube_dir: Path) -> None:
        records = scan_softube([mock_softube_dir])
        assert all(r.category == "compressor" for r in records)

    def test_tags_preserved(self, mock_softube_dir: Path) -> None:
        records = scan_softube([mock_softube_dir])
        r = next(r for r in records if r.name == "Bass Smooth")
        assert "Compression" in r.tags
        assert "Electric Bass" in r.tags

    def test_empty(self, tmp_path: Path) -> None:
        assert scan_softube([tmp_path]) == []
