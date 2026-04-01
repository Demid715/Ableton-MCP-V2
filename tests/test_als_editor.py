"""Tests for Task 7: .als Parser — Read/Write Round-trip.

Tests verify:
1. als_read parses gzip XML into lxml DOM
2. als_write produces gzip-compressed output
3. Round-trip (read → write → read) preserves DOM
4. Backup (.bak) is created automatically on write
5. Graceful error on corrupted/invalid files
"""

import gzip
import os
from pathlib import Path

import pytest
from lxml import etree

from src.als_editor.parser import ALSParseError, als_get_version, als_read, als_write

# ---------------------------------------------------------------------------
# Minimal Ableton Live 11 .als XML for testing
# ---------------------------------------------------------------------------
MINIMAL_ALS_XML = b"""\
<?xml version="1.0" encoding="UTF-8"?>
<Ableton MajorVersion="5" MinorVersion="11.0.12" SchemaChangeCount="3" Creator="Ableton Live 11.0.12">
    <LiveSet>
        <Tracks>
            <MidiTrack Id="0">
                <Name><EffectiveName Value="Test MIDI"/></Name>
                <DeviceChain>
                    <MainSequencer>
                        <ClipSlotList/>
                    </MainSequencer>
                </DeviceChain>
            </MidiTrack>
        </Tracks>
        <MasterTrack>
            <Name><EffectiveName Value="Master"/></Name>
        </MasterTrack>
        <Transport>
            <Tempo><Manual Value="95"/></Tempo>
        </Transport>
    </LiveSet>
</Ableton>
"""


@pytest.fixture
def als_file(tmp_path: Path) -> Path:
    """Create a minimal gzip-compressed .als file."""
    path = tmp_path / "test_project.als"
    with gzip.open(path, "wb") as f:
        f.write(MINIMAL_ALS_XML)
    return path


@pytest.fixture
def corrupted_file(tmp_path: Path) -> Path:
    """Create a corrupted (non-gzip) file with .als extension."""
    path = tmp_path / "corrupted.als"
    path.write_bytes(b"this is not gzip data at all")
    return path


@pytest.fixture
def invalid_xml_als(tmp_path: Path) -> Path:
    """Create a gzip file containing invalid XML."""
    path = tmp_path / "bad_xml.als"
    with gzip.open(path, "wb") as f:
        f.write(b"<not valid xml <<>>")
    return path


# ===========================================================================
# Test: als_read
# ===========================================================================


class TestAlsRead:
    def test_als_read_valid_file(self, als_file: Path):
        """Parse a valid .als → DOM with correct root tag."""
        tree = als_read(als_file)
        root = tree.getroot()
        assert root.tag == "Ableton"
        assert root.get("MajorVersion") == "5"

    def test_als_read_contains_liveset(self, als_file: Path):
        """DOM contains LiveSet element."""
        tree = als_read(als_file)
        liveset = tree.find(".//LiveSet")
        assert liveset is not None

    def test_als_read_contains_tracks(self, als_file: Path):
        """DOM contains Tracks with MidiTrack."""
        tree = als_read(als_file)
        tracks = tree.findall(".//MidiTrack")
        assert len(tracks) >= 1

    def test_als_read_tempo(self, als_file: Path):
        """Reads tempo value correctly."""
        tree = als_read(als_file)
        tempo_el = tree.find(".//Transport/Tempo/Manual")
        assert tempo_el is not None
        assert tempo_el.get("Value") == "95"

    def test_als_read_file_not_found(self):
        """FileNotFoundError on non-existent path."""
        with pytest.raises(FileNotFoundError):
            als_read("/nonexistent/path/project.als")

    def test_als_read_corrupted(self, corrupted_file: Path):
        """ALSParseError on non-gzip data."""
        with pytest.raises(ALSParseError, match="Not a valid gzip"):
            als_read(corrupted_file)

    def test_als_read_invalid_xml(self, invalid_xml_als: Path):
        """ALSParseError on invalid XML inside gzip."""
        with pytest.raises(ALSParseError, match="Invalid XML"):
            als_read(invalid_xml_als)


# ===========================================================================
# Test: als_write
# ===========================================================================


class TestAlsWrite:
    def test_als_write_creates_file(self, als_file: Path, tmp_path: Path):
        """Write produces a file on disk."""
        tree = als_read(als_file)
        out_path = tmp_path / "output.als"
        result = als_write(tree, out_path)
        assert result.exists()
        assert result == out_path

    def test_als_gzip_compression(self, als_file: Path, tmp_path: Path):
        """Output file is valid gzip."""
        tree = als_read(als_file)
        out_path = tmp_path / "output.als"
        als_write(tree, out_path)

        # Verify it's gzip by reading the magic bytes
        with open(out_path, "rb") as f:
            magic = f.read(2)
        assert magic == b"\x1f\x8b", "Output is not gzip compressed"

        # Verify it decompresses without error
        with gzip.open(out_path, "rb") as f:
            data = f.read()
        assert len(data) > 0

    def test_als_backup_created(self, als_file: Path):
        """Backup .bak is created when overwriting existing file."""
        tree = als_read(als_file)
        # Write back to same file → should create .als.bak
        als_write(tree, als_file)
        backup = als_file.with_suffix(".als.bak")
        assert backup.exists(), f"Backup not found: {backup}"

    def test_als_backup_not_created_for_new_file(self, als_file: Path, tmp_path: Path):
        """No backup when writing to a new (non-existing) path."""
        tree = als_read(als_file)
        new_path = tmp_path / "brand_new.als"
        als_write(tree, new_path)
        backup = new_path.with_suffix(".als.bak")
        assert not backup.exists()


# ===========================================================================
# Test: Round-trip
# ===========================================================================


class TestAlsRoundTrip:
    def test_als_write_roundtrip(self, als_file: Path, tmp_path: Path):
        """read → write → read produces identical DOM."""
        tree1 = als_read(als_file)
        out_path = tmp_path / "roundtrip.als"
        als_write(tree1, out_path)
        tree2 = als_read(out_path)

        # Compare serialized XML
        xml1 = etree.tostring(tree1, pretty_print=True)
        xml2 = etree.tostring(tree2, pretty_print=True)
        assert xml1 == xml2

    def test_roundtrip_preserves_attributes(self, als_file: Path, tmp_path: Path):
        """Round-trip preserves MajorVersion and Creator attributes."""
        tree1 = als_read(als_file)
        out_path = tmp_path / "roundtrip2.als"
        als_write(tree1, out_path)
        tree2 = als_read(out_path)

        root1 = tree1.getroot()
        root2 = tree2.getroot()
        assert root1.get("MajorVersion") == root2.get("MajorVersion")
        assert root1.get("Creator") == root2.get("Creator")
        assert root1.get("MinorVersion") == root2.get("MinorVersion")

    def test_roundtrip_preserves_track_count(self, als_file: Path, tmp_path: Path):
        """Round-trip preserves number of tracks."""
        tree1 = als_read(als_file)
        out_path = tmp_path / "roundtrip3.als"
        als_write(tree1, out_path)
        tree2 = als_read(out_path)

        tracks1 = tree1.findall(".//MidiTrack")
        tracks2 = tree2.findall(".//MidiTrack")
        assert len(tracks1) == len(tracks2)


# ===========================================================================
# Test: als_get_version
# ===========================================================================


class TestAlsGetVersion:
    def test_get_version(self, als_file: Path):
        """Returns version info dict."""
        tree = als_read(als_file)
        version = als_get_version(tree)
        assert version["MajorVersion"] == "5"
        assert version["MinorVersion"] == "11.0.12"
        assert version["Creator"] == "Ableton Live 11.0.12"


# ===========================================================================
# Test: Real .als file (if available)
# ===========================================================================

# Path to a real Ableton .als for integration testing
# Check common locations; only use files that are actual gzip (magic bytes 1f 8b)
def _find_real_als() -> Path | None:
    # First check fixtures dir
    fixture = Path(__file__).parent / "fixtures" / "real_project.als"
    if fixture.exists():
        return fixture
    # Fallback to temp locations
    candidates = list(
        Path(os.environ.get("TEMP", "/tmp")).glob("tmp*/User Library/Sets/Template.als")
    )
    for p in candidates:
        try:
            with open(p, "rb") as f:
                if f.read(2) == b"\x1f\x8b":
                    return p
        except OSError:
            continue
    return None


REAL_ALS_PATH = _find_real_als()


@pytest.mark.skipif(REAL_ALS_PATH is None, reason="No real .als file found")
class TestRealAlsFile:
    def test_read_real_als(self):
        """Parse a real Ableton Template.als."""
        tree = als_read(REAL_ALS_PATH)
        root = tree.getroot()
        assert root.tag == "Ableton"
        assert root.get("MajorVersion") in {"5", "6"}

    def test_real_als_roundtrip(self, tmp_path: Path):
        """Round-trip a real .als file."""
        tree = als_read(REAL_ALS_PATH)
        out_path = tmp_path / "template_roundtrip.als"
        als_write(tree, out_path)
        tree2 = als_read(out_path)

        xml1 = etree.tostring(tree, pretty_print=True)
        xml2 = etree.tostring(tree2, pretty_print=True)
        assert xml1 == xml2
