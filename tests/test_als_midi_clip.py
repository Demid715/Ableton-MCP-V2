"""Tests for Task 9: Arrangement MIDI Clip Creator.

Tests verify:
1. Single clip with notes creates valid XML
2. Multiple clips at different positions
3. Notes have correct pitch/time/duration/velocity
4. Overlap detection raises error
5. XML structure contains MidiClip/KeyTracks/MidiNoteEvent
"""

import gzip
from pathlib import Path

import pytest
from lxml import etree

from src.als_editor.midi_clip import ALSMidiClipError, als_add_midi_clip
from src.als_editor.parser import als_read, als_write
from src.als_editor.structure import als_get_structure

# Minimal .als with one empty MIDI track
EMPTY_MIDI_TRACK_XML = b"""\
<?xml version="1.0" encoding="UTF-8"?>
<Ableton MajorVersion="5" MinorVersion="11.0.12" SchemaChangeCount="3" Creator="Ableton Live 11.0.12">
    <LiveSet>
        <Tracks>
            <MidiTrack Id="3">
                <Name><EffectiveName Value="Piano"/></Name>
                <ColorIndex Value="5"/>
                <DeviceChain>
                    <MainSequencer>
                        <ClipTimeable>
                            <ArrangerAutomation>
                                <Events/>
                            </ArrangerAutomation>
                        </ClipTimeable>
                        <ClipSlotList/>
                    </MainSequencer>
                </DeviceChain>
            </MidiTrack>
            <MidiTrack Id="4">
                <Name><EffectiveName Value="Bass"/></Name>
                <ColorIndex Value="10"/>
                <DeviceChain>
                    <MainSequencer>
                        <ClipTimeable>
                            <ArrangerAutomation>
                                <Events/>
                            </ArrangerAutomation>
                        </ClipTimeable>
                        <ClipSlotList/>
                    </MainSequencer>
                </DeviceChain>
            </MidiTrack>
        </Tracks>
        <MasterTrack>
            <Name><EffectiveName Value="Master"/></Name>
            <DeviceChain>
                <Mixer>
                    <Tempo><Manual Value="95"/></Tempo>
                </Mixer>
            </DeviceChain>
        </MasterTrack>
    </LiveSet>
</Ableton>
"""


@pytest.fixture
def als_file(tmp_path: Path) -> Path:
    """Create .als with empty MIDI tracks."""
    path = tmp_path / "project.als"
    with gzip.open(path, "wb") as f:
        f.write(EMPTY_MIDI_TRACK_XML)
    return path


@pytest.fixture
def tree(als_file: Path) -> etree._ElementTree:
    return als_read(als_file)


# ===========================================================================
# Test: Single clip
# ===========================================================================


class TestAddMidiClipSingle:
    def test_add_midi_clip_single(self, tree):
        """1 clip with 4 notes creates valid XML."""
        notes = [
            {"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 100},
            {"pitch": 64, "time": 1.0, "duration": 1.0, "velocity": 90},
            {"pitch": 67, "time": 2.0, "duration": 1.0, "velocity": 80},
            {"pitch": 72, "time": 3.0, "duration": 1.0, "velocity": 110},
        ]
        result = als_add_midi_clip(tree, track_index=0, position=0, length=16, notes=notes)
        assert result is tree  # returns same tree

        # Verify via structure reader
        structure = als_get_structure(tree)
        piano = next(t for t in structure["tracks"] if t["name"] == "Piano")
        assert len(piano["arrangement_clips"]) == 1
        clip = piano["arrangement_clips"][0]
        assert clip["position"] == 0.0
        assert clip["length"] == 16.0
        assert clip["is_midi"] is True

    def test_clip_has_name(self, tree):
        notes = [{"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 100}]
        als_add_midi_clip(tree, 0, 0, 8, notes, name="My Melody")
        structure = als_get_structure(tree)
        piano = next(t for t in structure["tracks"] if t["name"] == "Piano")
        assert piano["arrangement_clips"][0]["name"] == "My Melody"

    def test_clip_roundtrip(self, tree, tmp_path):
        """Clip survives write → read round-trip."""
        notes = [
            {"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 100},
            {"pitch": 64, "time": 1.0, "duration": 0.5, "velocity": 80},
        ]
        als_add_midi_clip(tree, 0, 0, 8, notes, name="Roundtrip Clip")
        out = tmp_path / "roundtrip.als"
        als_write(tree, out)
        tree2 = als_read(out)
        structure = als_get_structure(tree2)
        piano = next(t for t in structure["tracks"] if t["name"] == "Piano")
        assert len(piano["arrangement_clips"]) == 1
        assert piano["arrangement_clips"][0]["name"] == "Roundtrip Clip"


# ===========================================================================
# Test: Multiple clips
# ===========================================================================


class TestAddMidiClipMultiple:
    def test_add_midi_clip_multiple(self, tree):
        """3 clips at different positions on same track."""
        for pos, name in [(0, "Intro"), (16, "Verse"), (48, "Chorus")]:
            notes = [{"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 100}]
            als_add_midi_clip(tree, 0, pos, 16, notes, name=name)

        structure = als_get_structure(tree)
        piano = next(t for t in structure["tracks"] if t["name"] == "Piano")
        assert len(piano["arrangement_clips"]) == 3
        names = [c["name"] for c in piano["arrangement_clips"]]
        assert names == ["Intro", "Verse", "Chorus"]

    def test_clips_on_different_tracks(self, tree):
        """Clips on different MIDI tracks."""
        als_add_midi_clip(tree, 0, 0, 16,
                          [{"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 100}],
                          name="Piano Part")
        als_add_midi_clip(tree, 1, 0, 16,
                          [{"pitch": 36, "time": 0.0, "duration": 4.0, "velocity": 110}],
                          name="Bass Part")

        structure = als_get_structure(tree)
        piano = next(t for t in structure["tracks"] if t["name"] == "Piano")
        bass = next(t for t in structure["tracks"] if t["name"] == "Bass")
        assert len(piano["arrangement_clips"]) == 1
        assert len(bass["arrangement_clips"]) == 1

    def test_clips_sorted_by_time(self, tree):
        """Clips inserted out of order are sorted by Time."""
        notes = [{"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 100}]
        als_add_midi_clip(tree, 0, 32, 16, notes, name="Third")
        als_add_midi_clip(tree, 0, 0, 16, notes, name="First")
        als_add_midi_clip(tree, 0, 16, 16, notes, name="Second")

        structure = als_get_structure(tree)
        piano = next(t for t in structure["tracks"] if t["name"] == "Piano")
        names = [c["name"] for c in piano["arrangement_clips"]]
        assert names == ["First", "Second", "Third"]


# ===========================================================================
# Test: Notes format
# ===========================================================================


class TestMidiClipNotesFormat:
    def test_notes_in_keytracks(self, tree):
        """XML contains MidiClip/KeyTracks/KeyTrack/Notes/MidiNoteEvent."""
        notes = [
            {"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 100},
            {"pitch": 64, "time": 0.0, "duration": 1.0, "velocity": 90},
        ]
        als_add_midi_clip(tree, 0, 0, 8, notes)

        # Find the clip in XML
        events = tree.find(".//MidiTrack/DeviceChain/MainSequencer/ClipTimeable/ArrangerAutomation/Events")
        assert events is not None
        clip = events[0]
        assert clip.tag == "MidiClip"

        key_tracks = clip.find("KeyTracks")
        assert key_tracks is not None
        assert len(key_tracks) == 2  # two pitches: 60 and 64

    def test_note_attributes(self, tree):
        """MidiNoteEvent has correct Time/Duration/Velocity."""
        notes = [{"pitch": 60, "time": 2.5, "duration": 0.75, "velocity": 95}]
        als_add_midi_clip(tree, 0, 0, 8, notes)

        events = tree.find(".//MidiTrack/DeviceChain/MainSequencer/ClipTimeable/ArrangerAutomation/Events")
        clip = events[0]
        note_event = clip.find(".//MidiNoteEvent")
        assert note_event is not None
        assert note_event.get("Time") == "2.5"
        assert note_event.get("Duration") == "0.75"
        assert note_event.get("Velocity") == "95"
        assert note_event.get("IsEnabled") == "true"

    def test_notes_grouped_by_pitch(self, tree):
        """Notes with same pitch are in same KeyTrack."""
        notes = [
            {"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 100},
            {"pitch": 60, "time": 2.0, "duration": 1.0, "velocity": 90},
            {"pitch": 64, "time": 1.0, "duration": 1.0, "velocity": 80},
        ]
        als_add_midi_clip(tree, 0, 0, 8, notes)

        events = tree.find(".//MidiTrack/DeviceChain/MainSequencer/ClipTimeable/ArrangerAutomation/Events")
        key_tracks = events[0].find("KeyTracks")
        assert len(key_tracks) == 2  # pitch 60 and 64

        # Find KeyTrack for pitch 60
        kt60 = None
        for kt in key_tracks:
            if kt.find("MidiKey").get("Value") == "60":
                kt60 = kt
                break
        assert kt60 is not None
        note_events = kt60.findall("Notes/MidiNoteEvent")
        assert len(note_events) == 2  # two notes on pitch 60

    def test_pitch_clamped(self, tree):
        """Pitch > 127 clamped to 127."""
        notes = [{"pitch": 200, "time": 0.0, "duration": 1.0, "velocity": 100}]
        als_add_midi_clip(tree, 0, 0, 8, notes)

        events = tree.find(".//MidiTrack/DeviceChain/MainSequencer/ClipTimeable/ArrangerAutomation/Events")
        kt = events[0].find(".//KeyTrack")
        assert kt.find("MidiKey").get("Value") == "127"

    def test_velocity_clamped(self, tree):
        """Velocity clamped to 1-127 range."""
        notes = [{"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 0}]
        als_add_midi_clip(tree, 0, 0, 8, notes)
        note_ev = tree.find(".//MidiNoteEvent")
        assert note_ev.get("Velocity") == "1"


# ===========================================================================
# Test: Overlap detection
# ===========================================================================


class TestMidiClipOverlap:
    def test_add_midi_clip_overlap_error(self, tree):
        """Overlapping positions raise error."""
        notes = [{"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 100}]
        als_add_midi_clip(tree, 0, 0, 16, notes)
        with pytest.raises(ALSMidiClipError, match="overlap"):
            als_add_midi_clip(tree, 0, 8, 16, notes)

    def test_adjacent_clips_ok(self, tree):
        """Adjacent clips (no gap, no overlap) are fine."""
        notes = [{"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 100}]
        als_add_midi_clip(tree, 0, 0, 16, notes)
        als_add_midi_clip(tree, 0, 16, 16, notes)  # starts exactly where first ends
        structure = als_get_structure(tree)
        piano = next(t for t in structure["tracks"] if t["name"] == "Piano")
        assert len(piano["arrangement_clips"]) == 2

    def test_overlap_on_different_tracks_ok(self, tree):
        """Same position on different tracks is fine."""
        notes = [{"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 100}]
        als_add_midi_clip(tree, 0, 0, 16, notes)
        als_add_midi_clip(tree, 1, 0, 16, notes)  # different track
        structure = als_get_structure(tree)
        assert len(structure["tracks"][0]["arrangement_clips"]) == 1
        assert len(structure["tracks"][1]["arrangement_clips"]) == 1


# ===========================================================================
# Test: Error handling
# ===========================================================================


class TestMidiClipErrors:
    def test_invalid_track_index(self, tree):
        notes = [{"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 100}]
        with pytest.raises(ALSMidiClipError, match="out of range"):
            als_add_midi_clip(tree, 99, 0, 8, notes)

    def test_negative_track_index(self, tree):
        notes = [{"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 100}]
        with pytest.raises(ALSMidiClipError, match="out of range"):
            als_add_midi_clip(tree, -1, 0, 8, notes)


# ===========================================================================
# Test: XML structure integrity
# ===========================================================================


class TestMidiClipXmlStructure:
    def test_midi_clip_has_loop(self, tree):
        """MidiClip has Loop element with LoopStart/LoopEnd."""
        notes = [{"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 100}]
        als_add_midi_clip(tree, 0, 0, 16, notes)

        clip = tree.find(".//MidiClip")
        loop = clip.find("Loop")
        assert loop is not None
        assert loop.find("LoopStart").get("Value") == "0"
        assert loop.find("LoopEnd").get("Value") == "16"
        assert loop.find("LoopOn").get("Value") == "true"

    def test_midi_clip_has_time_bounds(self, tree):
        """MidiClip has CurrentStart/CurrentEnd."""
        notes = [{"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 100}]
        als_add_midi_clip(tree, 0, 8, 16, notes)

        clip = tree.find(".//MidiClip")
        assert clip.get("Time") == "8"
        assert clip.find("CurrentStart").get("Value") == "8"
        assert clip.find("CurrentEnd").get("Value") == "24"  # 8 + 16


# ===========================================================================
# Test: Real .als file
# ===========================================================================


class TestMidiClipRealFile:
    def test_add_clip_to_real_file(self, real_als_tree):
        """Adding a MIDI clip to real .als works."""
        notes = [
            {"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 100},
            {"pitch": 64, "time": 1.0, "duration": 1.0, "velocity": 90},
        ]
        als_add_midi_clip(real_als_tree, 0, 0, 16, notes, name="Test Clip")

        structure = als_get_structure(real_als_tree)
        synth = structure["tracks"][0]
        arr_clips = synth["arrangement_clips"]
        assert len(arr_clips) >= 1
        test_clip = next((c for c in arr_clips if c["name"] == "Test Clip"), None)
        assert test_clip is not None
        assert test_clip["position"] == 0.0
        assert test_clip["length"] == 16.0
