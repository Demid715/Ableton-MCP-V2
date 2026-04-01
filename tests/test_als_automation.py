"""Tests for Task 11: Arrangement Automation Editor."""

import gzip
from pathlib import Path

import pytest
from lxml import etree

from src.als_editor.automation import (
    als_add_automation,
    als_delete_automation,
    als_edit_automation,
    als_get_automation,
    als_list_automations,
)
from src.als_editor.midi_clip import ALSMidiClipError
from src.als_editor.parser import als_read

# .als with one MIDI track + one Audio track
TRACK_XML = b"""\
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
                </DeviceChain>
            </MidiTrack>
            <AudioTrack Id="4">
                <Name><EffectiveName Value="Audio"/></Name>
                <DeviceChain>
                    <MainSequencer>
                        <ClipTimeable>
                            <ArrangerAutomation><Events/></ArrangerAutomation>
                        </ClipTimeable>
                        <ClipSlotList/>
                    </MainSequencer>
                </DeviceChain>
            </AudioTrack>
        </Tracks>
        <MasterTrack>
            <Name><EffectiveName Value="Master"/></Name>
            <DeviceChain><Mixer><Tempo><Manual Value="120"/></Tempo></Mixer></DeviceChain>
        </MasterTrack>
    </LiveSet>
</Ableton>
"""


@pytest.fixture
def als_file(tmp_path: Path) -> Path:
    path = tmp_path / "project.als"
    with gzip.open(path, "wb") as f:
        f.write(TRACK_XML)
    return path


@pytest.fixture
def tree(als_file: Path) -> etree._ElementTree:
    return als_read(als_file)


# ===========================================================================
# Test: als_add_automation
# ===========================================================================


class TestAddAutomation:
    def test_add_automation_volume(self, tree: etree._ElementTree) -> None:
        """FloatEvent elements created in XML."""
        points = [(0.0, 0.0), (16.0, 1.0)]
        als_add_automation(tree, 0, "Volume", points)

        # Check XML structure
        env = tree.find(".//AutomationEnvelope")
        assert env is not None
        target = env.find("EnvelopeTarget")
        assert target is not None
        assert target.find("ParamName").get("Value") == "Volume"
        assert target.find("PointeeId") is not None

        events = env.find("Automation/Events")
        assert events is not None
        float_events = list(events)
        assert len(float_events) == 2
        assert float_events[0].tag == "FloatEvent"

    def test_add_automation_device_param(self, tree: etree._ElementTree) -> None:
        """Envelope on device parameter (e.g. EQ Eight)."""
        points = [(0.0, 0.5), (8.0, 0.8), (16.0, 0.3)]
        als_add_automation(tree, 0, "EQ Eight Frequency", points)

        result = als_get_automation(tree, 0, "EQ Eight Frequency")
        assert len(result) == 3
        assert result[0]["value"] == 0.5
        assert result[2]["value"] == 0.3

    def test_automation_points_format(self, tree: etree._ElementTree) -> None:
        """Points [(0, 0.0), (16, 1.0)] produce correct FloatEvent XML."""
        points = [(0.0, 0.0), (16.0, 1.0)]
        als_add_automation(tree, 0, "Volume", points)

        float_events = tree.findall(".//FloatEvent")
        assert len(float_events) == 2

        assert float_events[0].get("Time") == "0.0"
        assert float_events[0].get("Value") == "0.0"
        assert float_events[1].get("Time") == "16.0"
        assert float_events[1].get("Value") == "1.0"

    def test_add_automation_sorted_points(self, tree: etree._ElementTree) -> None:
        """Points inserted out of order are sorted by time."""
        points = [(16.0, 1.0), (0.0, 0.0), (8.0, 0.5)]
        als_add_automation(tree, 0, "Pan", points)

        result = als_get_automation(tree, 0, "Pan")
        times = [p["time"] for p in result]
        assert times == [0.0, 8.0, 16.0]

    def test_add_automation_duplicate_param_error(self, tree: etree._ElementTree) -> None:
        """Adding automation for same param twice raises error."""
        points = [(0.0, 0.5)]
        als_add_automation(tree, 0, "Volume", points)
        with pytest.raises(ALSMidiClipError, match="already exists"):
            als_add_automation(tree, 0, "Volume", [(4.0, 0.8)])

    def test_add_automation_on_audio_track(self, tree: etree._ElementTree) -> None:
        """Automation works on audio tracks too."""
        points = [(0.0, 0.7), (32.0, 0.3)]
        als_add_automation(tree, 1, "Volume", points)

        result = als_get_automation(tree, 1, "Volume")
        assert len(result) == 2

    def test_add_automation_invalid_track(self, tree: etree._ElementTree) -> None:
        """Invalid track index raises error."""
        with pytest.raises(ALSMidiClipError, match="out of range"):
            als_add_automation(tree, 99, "Volume", [(0.0, 0.5)])

    def test_add_automation_custom_pointee_id(self, tree: etree._ElementTree) -> None:
        """Custom pointee_id is used."""
        als_add_automation(tree, 0, "Volume", [(0.0, 0.5)], pointee_id=42)
        env = tree.find(".//AutomationEnvelope")
        pointee = env.find("EnvelopeTarget/PointeeId")
        assert pointee.get("Value") == "42"


# ===========================================================================
# Test: als_edit_automation
# ===========================================================================


class TestEditAutomation:
    def test_edit_automation_replaces(self, tree: etree._ElementTree) -> None:
        """Old points replaced with new ones."""
        als_add_automation(tree, 0, "Volume", [(0.0, 0.0), (16.0, 1.0)])

        new_points = [(0.0, 0.5), (8.0, 0.8), (16.0, 0.2)]
        als_edit_automation(tree, 0, "Volume", new_points)

        result = als_get_automation(tree, 0, "Volume")
        assert len(result) == 3
        assert result[0]["value"] == 0.5
        assert result[1]["value"] == 0.8
        assert result[2]["value"] == 0.2

    def test_edit_nonexistent_raises(self, tree: etree._ElementTree) -> None:
        """Editing non-existent automation raises error."""
        with pytest.raises(ALSMidiClipError, match="No automation"):
            als_edit_automation(tree, 0, "Volume", [(0.0, 0.5)])

    def test_edit_preserves_envelope_target(self, tree: etree._ElementTree) -> None:
        """Edit doesn't change EnvelopeTarget."""
        als_add_automation(tree, 0, "Volume", [(0.0, 0.0)], pointee_id=999)
        als_edit_automation(tree, 0, "Volume", [(0.0, 1.0)])

        env = tree.find(".//AutomationEnvelope")
        assert env.find("EnvelopeTarget/PointeeId").get("Value") == "999"
        assert env.find("EnvelopeTarget/ParamName").get("Value") == "Volume"


# ===========================================================================
# Test: als_delete_automation
# ===========================================================================


class TestDeleteAutomation:
    def test_delete_automation(self, tree: etree._ElementTree) -> None:
        """Envelope removed after delete."""
        als_add_automation(tree, 0, "Volume", [(0.0, 0.5)])
        assert len(als_list_automations(tree, 0)) == 1

        als_delete_automation(tree, 0, "Volume")
        assert len(als_list_automations(tree, 0)) == 0

    def test_delete_nonexistent_raises(self, tree: etree._ElementTree) -> None:
        """Deleting non-existent automation raises error."""
        with pytest.raises(ALSMidiClipError, match="No automation"):
            als_delete_automation(tree, 0, "Volume")

    def test_delete_one_of_many(self, tree: etree._ElementTree) -> None:
        """Delete one envelope, others remain."""
        als_add_automation(tree, 0, "Volume", [(0.0, 0.5)])
        als_add_automation(tree, 0, "Pan", [(0.0, 0.0)])
        als_add_automation(tree, 0, "Send A", [(0.0, 0.3)])
        assert len(als_list_automations(tree, 0)) == 3

        als_delete_automation(tree, 0, "Pan")
        remaining = als_list_automations(tree, 0)
        assert len(remaining) == 2
        names = [r["param_name"] for r in remaining]
        assert "Volume" in names
        assert "Send A" in names
        assert "Pan" not in names


# ===========================================================================
# Test: als_get_automation
# ===========================================================================


class TestGetAutomation:
    def test_get_empty(self, tree: etree._ElementTree) -> None:
        """No automation returns empty list."""
        result = als_get_automation(tree, 0, "Volume")
        assert result == []

    def test_get_returns_sorted(self, tree: etree._ElementTree) -> None:
        """Points returned sorted by time."""
        als_add_automation(tree, 0, "Volume", [(16.0, 1.0), (0.0, 0.0), (8.0, 0.5)])
        result = als_get_automation(tree, 0, "Volume")
        assert [p["time"] for p in result] == [0.0, 8.0, 16.0]
        assert [p["value"] for p in result] == [0.0, 0.5, 1.0]


# ===========================================================================
# Test: als_list_automations
# ===========================================================================


class TestListAutomations:
    def test_list_empty(self, tree: etree._ElementTree) -> None:
        """No automations returns empty list."""
        assert als_list_automations(tree, 0) == []

    def test_list_multiple(self, tree: etree._ElementTree) -> None:
        """Lists all automations with point counts."""
        als_add_automation(tree, 0, "Volume", [(0.0, 0.5), (16.0, 1.0)])
        als_add_automation(tree, 0, "Pan", [(0.0, 0.0)])

        result = als_list_automations(tree, 0)
        assert len(result) == 2

        by_name = {r["param_name"]: r for r in result}
        assert by_name["Volume"]["point_count"] == 2
        assert by_name["Pan"]["point_count"] == 1


# ===========================================================================
# Test: Real .als file
# ===========================================================================


class TestAutomationRealFile:
    def test_add_automation_to_real(self, real_als_tree: etree._ElementTree) -> None:
        """Add automation to real .als Cosmic Synth track."""
        points = [(0.0, 0.0), (16.0, 0.8), (32.0, 0.5)]
        als_add_automation(real_als_tree, 0, "Volume", points)

        result = als_get_automation(real_als_tree, 0, "Volume")
        assert len(result) == 3
        assert result[0]["value"] == 0.0
        assert result[2]["value"] == 0.5

    def test_edit_automation_on_real(self, real_als_tree: etree._ElementTree) -> None:
        """Add then edit automation on real .als."""
        als_add_automation(real_als_tree, 0, "Pan", [(0.0, 0.5)])
        als_edit_automation(real_als_tree, 0, "Pan", [(0.0, 0.0), (8.0, 1.0)])

        result = als_get_automation(real_als_tree, 0, "Pan")
        assert len(result) == 2

    def test_list_automations_on_real(self, real_als_tree: etree._ElementTree) -> None:
        """List automations after adding to real .als."""
        als_add_automation(real_als_tree, 0, "Volume", [(0.0, 0.5)])
        als_add_automation(real_als_tree, 0, "Pan", [(0.0, 0.0)])

        result = als_list_automations(real_als_tree, 0)
        assert len(result) >= 2
