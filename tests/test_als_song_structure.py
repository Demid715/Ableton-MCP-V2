"""Tests for Task 12: Song Structure Helpers (markers, loop, device)."""

import gzip
from pathlib import Path

import pytest
from lxml import etree

from src.als_editor.midi_clip import ALSMidiClipError
from src.als_editor.parser import als_read
from src.als_editor.song_structure import (
    als_add_device,
    als_get_loop,
    als_get_markers,
    als_list_devices,
    als_set_loop,
    als_set_markers,
)

# Full-featured .als with tracks, Transport, Locators
FULL_XML = b"""\
<?xml version="1.0" encoding="UTF-8"?>
<Ableton MajorVersion="5" MinorVersion="11.0.12" SchemaChangeCount="3" Creator="Ableton Live 11.0.12">
    <LiveSet>
        <Tracks>
            <MidiTrack Id="3">
                <Name><EffectiveName Value="Synth"/></Name>
                <DeviceChain>
                    <MainSequencer>
                        <ClipTimeable>
                            <ArrangerAutomation><Events/></ArrangerAutomation>
                        </ClipTimeable>
                        <ClipSlotList/>
                    </MainSequencer>
                    <DeviceChain>
                        <Devices>
                            <PluginDevice Id="10">
                                <LomId Value="0"/>
                                <IsOn Value="true"/>
                                <Name Value="Serum"/>
                            </PluginDevice>
                        </Devices>
                    </DeviceChain>
                </DeviceChain>
            </MidiTrack>
            <AudioTrack Id="4">
                <Name><EffectiveName Value="Vocals"/></Name>
                <DeviceChain>
                    <MainSequencer>
                        <ClipTimeable>
                            <ArrangerAutomation><Events/></ArrangerAutomation>
                        </ClipTimeable>
                        <ClipSlotList/>
                    </MainSequencer>
                    <DeviceChain>
                        <Devices/>
                    </DeviceChain>
                </DeviceChain>
            </AudioTrack>
            <ReturnTrack Id="5">
                <Name><EffectiveName Value="Reverb Bus"/></Name>
                <DeviceChain>
                    <DeviceChain>
                        <Devices>
                            <AudioEffectDevice Id="11">
                                <LomId Value="0"/>
                                <IsOn Value="true"/>
                                <Name Value="Reverb"/>
                            </AudioEffectDevice>
                        </Devices>
                    </DeviceChain>
                </DeviceChain>
            </ReturnTrack>
        </Tracks>
        <MasterTrack>
            <Name><EffectiveName Value="Master"/></Name>
            <DeviceChain><Mixer><Tempo><Manual Value="95"/></Tempo></Mixer></DeviceChain>
        </MasterTrack>
        <Transport>
            <LoopOn Value="false"/>
            <LoopStart Value="0"/>
            <LoopLength Value="16"/>
        </Transport>
        <Locators>
            <Locators>
                <Locator Id="20">
                    <Time Value="0"/>
                    <Name Value="Start"/>
                </Locator>
            </Locators>
        </Locators>
    </LiveSet>
</Ableton>
"""


@pytest.fixture
def als_file(tmp_path: Path) -> Path:
    path = tmp_path / "project.als"
    with gzip.open(path, "wb") as f:
        f.write(FULL_XML)
    return path


@pytest.fixture
def tree(als_file: Path) -> etree._ElementTree:
    return als_read(als_file)


# ===========================================================================
# Test: Markers (Locators)
# ===========================================================================


class TestSetMarkers:
    def test_set_markers(self, tree: etree._ElementTree) -> None:
        """Locator elements created in XML."""
        markers = [
            {"name": "Intro", "time": 0.0},
            {"name": "Verse", "time": 32.0},
            {"name": "Chorus", "time": 64.0},
        ]
        als_set_markers(tree, markers)

        locators = tree.findall(".//Locators/Locators/Locator")
        assert len(locators) == 3

        names = [loc.find("Name").get("Value") for loc in locators]
        assert names == ["Intro", "Verse", "Chorus"]

    def test_set_markers_replaces_existing(self, tree: etree._ElementTree) -> None:
        """Setting markers replaces the old ones."""
        # XML already has 1 marker ("Start")
        existing = als_get_markers(tree)
        assert len(existing) == 1

        als_set_markers(tree, [{"name": "New", "time": 16.0}])
        markers = als_get_markers(tree)
        assert len(markers) == 1
        assert markers[0]["name"] == "New"

    def test_set_markers_sorted(self, tree: etree._ElementTree) -> None:
        """Markers sorted by time in XML."""
        markers = [
            {"name": "Chorus", "time": 64.0},
            {"name": "Intro", "time": 0.0},
            {"name": "Verse", "time": 32.0},
        ]
        als_set_markers(tree, markers)
        result = als_get_markers(tree)
        assert [m["name"] for m in result] == ["Intro", "Verse", "Chorus"]

    def test_set_empty_markers(self, tree: etree._ElementTree) -> None:
        """Setting empty list clears markers."""
        als_set_markers(tree, [])
        assert als_get_markers(tree) == []

    def test_marker_time_values(self, tree: etree._ElementTree) -> None:
        """Marker time values are correct floats."""
        markers = [
            {"name": "A", "time": 0.0},
            {"name": "B", "time": 48.5},
        ]
        als_set_markers(tree, markers)
        result = als_get_markers(tree)
        assert result[0]["time"] == 0.0
        assert result[1]["time"] == 48.5


class TestGetMarkers:
    def test_get_existing_markers(self, tree: etree._ElementTree) -> None:
        """Reads pre-existing marker from XML."""
        markers = als_get_markers(tree)
        assert len(markers) == 1
        assert markers[0]["name"] == "Start"
        assert markers[0]["time"] == 0.0

    def test_get_markers_no_locators(self) -> None:
        """Returns empty list when no Locators element."""
        xml = b"""\
<?xml version="1.0" encoding="UTF-8"?>
<Ableton MajorVersion="5"><LiveSet><Tracks/><MasterTrack/></LiveSet></Ableton>"""
        import gzip
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".als", delete=False) as f:
            with gzip.open(f.name, "wb") as gz:
                gz.write(xml)
            tree = als_read(Path(f.name))
        assert als_get_markers(tree) == []


# ===========================================================================
# Test: Loop Region
# ===========================================================================


class TestSetLoop:
    def test_set_loop_region(self, tree: etree._ElementTree) -> None:
        """Loop Start/Length in XML."""
        als_set_loop(tree, start=16.0, length=32.0, enabled=True)

        transport = tree.find(".//Transport")
        assert transport is not None
        assert transport.find("LoopOn").get("Value") == "true"
        assert transport.find("LoopStart").get("Value") == "16.0"
        assert transport.find("LoopLength").get("Value") == "32.0"

    def test_set_loop_disabled(self, tree: etree._ElementTree) -> None:
        """Loop can be disabled."""
        als_set_loop(tree, start=0.0, length=16.0, enabled=False)
        loop = als_get_loop(tree)
        assert loop["enabled"] is False

    def test_set_loop_updates_existing(self, tree: etree._ElementTree) -> None:
        """Overwrites existing Transport loop values."""
        # XML already has LoopStart=0, LoopLength=16
        als_set_loop(tree, start=8.0, length=64.0)
        loop = als_get_loop(tree)
        assert loop["start"] == 8.0
        assert loop["length"] == 64.0


class TestGetLoop:
    def test_get_existing_loop(self, tree: etree._ElementTree) -> None:
        """Reads pre-existing loop from XML."""
        loop = als_get_loop(tree)
        assert loop["start"] == 0.0
        assert loop["length"] == 16.0
        assert loop["enabled"] is False

    def test_get_loop_no_transport(self) -> None:
        """Returns defaults when no Transport element."""
        xml = b"""\
<?xml version="1.0" encoding="UTF-8"?>
<Ableton MajorVersion="5"><LiveSet><Tracks/><MasterTrack/></LiveSet></Ableton>"""
        import gzip
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".als", delete=False) as f:
            with gzip.open(f.name, "wb") as gz:
                gz.write(xml)
            tree = als_read(Path(f.name))
        loop = als_get_loop(tree)
        assert loop["start"] == 0.0
        assert loop["length"] == 0.0
        assert loop["enabled"] is False


# ===========================================================================
# Test: Device insertion (XML)
# ===========================================================================


class TestAddDevice:
    def test_add_device_xml(self, tree: etree._ElementTree) -> None:
        """Device element appears in DeviceChain."""
        als_add_device(tree, 1, "Pro-Q 3", "AudioEffectDevice")

        devices = als_list_devices(tree, 1)
        assert len(devices) == 1
        assert devices[0]["name"] == "Pro-Q 3"
        assert devices[0]["type"] == "AudioEffectDevice"
        assert devices[0]["enabled"] is True

    def test_add_device_to_existing(self, tree: etree._ElementTree) -> None:
        """Adding device to track that already has devices."""
        # Track 0 already has Serum
        existing = als_list_devices(tree, 0)
        assert len(existing) == 1
        assert existing[0]["name"] == "Serum"

        als_add_device(tree, 0, "Pro-C 2", "AudioEffectDevice")
        devices = als_list_devices(tree, 0)
        assert len(devices) == 2
        names = [d["name"] for d in devices]
        assert "Serum" in names
        assert "Pro-C 2" in names

    def test_add_device_to_return(self, tree: etree._ElementTree) -> None:
        """Device added to return track."""
        als_add_device(tree, 2, "Delay", "AudioEffectDevice")
        devices = als_list_devices(tree, 2)
        assert len(devices) == 2  # Reverb + Delay

    def test_add_device_invalid_track(self, tree: etree._ElementTree) -> None:
        """Invalid track index raises error."""
        with pytest.raises(ALSMidiClipError, match="out of range"):
            als_add_device(tree, 99, "EQ", "AudioEffectDevice")

    def test_add_device_has_unique_id(self, tree: etree._ElementTree) -> None:
        """Each added device gets a unique Id."""
        als_add_device(tree, 1, "EQ1", "AudioEffectDevice")
        als_add_device(tree, 1, "EQ2", "AudioEffectDevice")
        devices = als_list_devices(tree, 1)
        ids = [d["id"] for d in devices]
        assert len(set(ids)) == len(ids)

    def test_add_midi_effect_device(self, tree: etree._ElementTree) -> None:
        """MidiEffectDevice type works."""
        als_add_device(tree, 0, "Arpeggiator", "MidiEffectDevice")
        devices = als_list_devices(tree, 0)
        arp = next(d for d in devices if d["name"] == "Arpeggiator")
        assert arp["type"] == "MidiEffectDevice"


class TestListDevices:
    def test_list_existing_device(self, tree: etree._ElementTree) -> None:
        """Lists pre-existing Serum on track 0."""
        devices = als_list_devices(tree, 0)
        assert len(devices) == 1
        assert devices[0]["name"] == "Serum"
        assert devices[0]["type"] == "PluginDevice"

    def test_list_empty_devices(self, tree: etree._ElementTree) -> None:
        """Empty Devices element returns empty list."""
        devices = als_list_devices(tree, 1)
        assert devices == []

    def test_list_return_track_device(self, tree: etree._ElementTree) -> None:
        """Lists device on return track."""
        devices = als_list_devices(tree, 2)
        assert len(devices) == 1
        assert devices[0]["name"] == "Reverb"


# ===========================================================================
# Test: Real .als file
# ===========================================================================


class TestSongStructureRealFile:
    def test_real_file_loop(self, real_als_tree: etree._ElementTree) -> None:
        """Real .als has loop region."""
        loop = als_get_loop(real_als_tree)
        assert loop["start"] == 8.0
        assert loop["length"] == 16.0

    def test_real_file_devices_cosmic_synth(self, real_als_tree: etree._ElementTree) -> None:
        """Cosmic Synth has 4 devices."""
        devices = als_list_devices(real_als_tree, 0)
        assert len(devices) == 4
        types = [d["type"] for d in devices]
        assert "InstrumentVector" in types  # Wavetable

    def test_real_file_return_track_device(self, real_als_tree: etree._ElementTree) -> None:
        """Return tracks have effects."""
        # Track 9 = A-Reverb (return), Track 10 = B-Delay (return)
        devs_a = als_list_devices(real_als_tree, 9)
        devs_b = als_list_devices(real_als_tree, 10)
        assert len(devs_a) >= 1
        assert len(devs_b) >= 1
