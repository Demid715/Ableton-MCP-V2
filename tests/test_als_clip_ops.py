"""Tests for Task 10: Arrangement Clip Operations (edit, delete, move, duplicate)."""

import gzip
from pathlib import Path

import pytest

from src.als_editor.clip_ops import (
    als_delete_clip,
    als_duplicate_clip,
    als_edit_clip,
    als_move_clip,
)
from src.als_editor.midi_clip import ALSMidiClipError, als_add_midi_clip
from src.als_editor.parser import als_read
from src.als_editor.structure import als_get_structure

# .als with one MIDI track, no clips
EMPTY_TRACK_XML = b"""\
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
        f.write(EMPTY_TRACK_XML)
    return path


@pytest.fixture
def tree_with_clip(als_file: Path):
    """Tree with one clip (Id auto-assigned) at pos=0, length=16."""
    tree = als_read(als_file)
    notes = [
        {"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 100},
        {"pitch": 64, "time": 1.0, "duration": 1.0, "velocity": 90},
    ]
    als_add_midi_clip(tree, 0, 0, 16, notes, name="Original", clip_id=100)
    return tree


def _get_clips(tree):
    s = als_get_structure(tree)
    return s["tracks"][0]["arrangement_clips"]


# ===========================================================================
# Test: als_edit_clip
# ===========================================================================


class TestEditClip:
    def test_edit_clip_notes(self, tree_with_clip):
        """Edit replaces notes in XML."""
        new_notes = [
            {"pitch": 48, "time": 0.0, "duration": 4.0, "velocity": 110},
            {"pitch": 55, "time": 4.0, "duration": 4.0, "velocity": 100},
            {"pitch": 60, "time": 8.0, "duration": 4.0, "velocity": 90},
        ]
        als_edit_clip(tree_with_clip, 0, "100", new_notes)

        # Check XML directly
        clip = tree_with_clip.find(".//MidiClip[@Id='100']")
        key_tracks = clip.find("KeyTracks")
        assert key_tracks is not None
        # 3 different pitches → 3 KeyTracks
        assert len(key_tracks) == 3

        # Verify pitch values
        pitches = sorted(
            int(kt.find("MidiKey").get("Value")) for kt in key_tracks
        )
        assert pitches == [48, 55, 60]

    def test_edit_preserves_position(self, tree_with_clip):
        """Edit doesn't change clip position or length."""
        als_edit_clip(tree_with_clip, 0, "100", [
            {"pitch": 72, "time": 0.0, "duration": 1.0, "velocity": 80},
        ])
        clips = _get_clips(tree_with_clip)
        assert clips[0]["position"] == 0.0
        assert clips[0]["length"] == 16.0

    def test_edit_nonexistent_clip(self, tree_with_clip):
        with pytest.raises(ALSMidiClipError, match="not found"):
            als_edit_clip(tree_with_clip, 0, "999", [])


# ===========================================================================
# Test: als_delete_clip
# ===========================================================================


class TestDeleteClip:
    def test_delete_clip(self, tree_with_clip):
        """Clip absent after delete."""
        assert len(_get_clips(tree_with_clip)) == 1
        als_delete_clip(tree_with_clip, 0, "100")
        assert len(_get_clips(tree_with_clip)) == 0

    def test_delete_nonexistent(self, tree_with_clip):
        with pytest.raises(ALSMidiClipError, match="not found"):
            als_delete_clip(tree_with_clip, 0, "999")

    def test_delete_one_of_many(self, tree_with_clip):
        """Delete middle clip, others remain."""
        notes = [{"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 100}]
        als_add_midi_clip(tree_with_clip, 0, 16, 16, notes, name="Second", clip_id=200)
        als_add_midi_clip(tree_with_clip, 0, 32, 16, notes, name="Third", clip_id=300)
        assert len(_get_clips(tree_with_clip)) == 3

        als_delete_clip(tree_with_clip, 0, "200")
        clips = _get_clips(tree_with_clip)
        assert len(clips) == 2
        names = [c["name"] for c in clips]
        assert "Original" in names
        assert "Third" in names
        assert "Second" not in names


# ===========================================================================
# Test: als_move_clip
# ===========================================================================


class TestMoveClip:
    def test_move_clip(self, tree_with_clip):
        """Move changes Time position."""
        als_move_clip(tree_with_clip, 0, "100", 32.0)
        clips = _get_clips(tree_with_clip)
        assert clips[0]["position"] == 32.0
        assert clips[0]["length"] == 16.0  # length preserved

    def test_move_updates_xml_attrs(self, tree_with_clip):
        """Move updates Time, CurrentStart, CurrentEnd."""
        als_move_clip(tree_with_clip, 0, "100", 48.0)
        clip = tree_with_clip.find(".//MidiClip[@Id='100']")
        assert clip.get("Time") == "48.0"
        assert clip.find("CurrentStart").get("Value") == "48.0"
        assert clip.find("CurrentEnd").get("Value") == "64.0"  # 48 + 16

    def test_move_overlap_error(self, tree_with_clip):
        """Move into overlap raises error and restores original."""
        notes = [{"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 100}]
        als_add_midi_clip(tree_with_clip, 0, 32, 16, notes, clip_id=200)
        with pytest.raises(ALSMidiClipError, match="overlap"):
            als_move_clip(tree_with_clip, 0, "100", 40.0)
        # Original position preserved
        clips = _get_clips(tree_with_clip)
        original = next(c for c in clips if c["id"] == "100")
        assert original["position"] == 0.0

    def test_move_nonexistent(self, tree_with_clip):
        with pytest.raises(ALSMidiClipError, match="not found"):
            als_move_clip(tree_with_clip, 0, "999", 0)


# ===========================================================================
# Test: als_duplicate_clip
# ===========================================================================


class TestDuplicateClip:
    def test_duplicate_clip(self, tree_with_clip):
        """Duplicate creates two clips with same notes."""
        als_duplicate_clip(tree_with_clip, 0, "100", 16.0)
        clips = _get_clips(tree_with_clip)
        assert len(clips) == 2

    def test_duplicate_positions(self, tree_with_clip):
        """Original at 0, duplicate at 16."""
        als_duplicate_clip(tree_with_clip, 0, "100", 16.0)
        clips = _get_clips(tree_with_clip)
        positions = sorted(c["position"] for c in clips)
        assert positions == [0.0, 16.0]

    def test_duplicate_preserves_notes(self, tree_with_clip):
        """Both clips have identical note content."""
        als_duplicate_clip(tree_with_clip, 0, "100", 16.0)

        # Get KeyTracks from both clips
        all_clips = tree_with_clip.findall(".//MidiClip")
        assert len(all_clips) == 2

        def get_pitches(clip):
            return sorted(
                int(kt.find("MidiKey").get("Value"))
                for kt in clip.findall(".//KeyTrack")
            )

        assert get_pitches(all_clips[0]) == get_pitches(all_clips[1])

    def test_duplicate_has_different_id(self, tree_with_clip):
        """Duplicate has a new unique ID."""
        als_duplicate_clip(tree_with_clip, 0, "100", 16.0)
        all_clips = tree_with_clip.findall(".//MidiClip")
        ids = [c.get("Id") for c in all_clips]
        assert len(set(ids)) == 2  # unique IDs

    def test_duplicate_has_copy_name(self, tree_with_clip):
        """Duplicate name has (copy) suffix."""
        als_duplicate_clip(tree_with_clip, 0, "100", 16.0)
        clips = _get_clips(tree_with_clip)
        dup = next(c for c in clips if c["position"] == 16.0)
        assert "(copy)" in dup["name"]

    def test_duplicate_overlap_error(self, tree_with_clip):
        """Duplicate into overlap raises error."""
        with pytest.raises(ALSMidiClipError, match="overlap"):
            als_duplicate_clip(tree_with_clip, 0, "100", 8.0)


# ===========================================================================
# Test: Real .als file
# ===========================================================================


class TestClipOpsRealFile:
    def test_add_and_move_on_real(self, real_als_tree):
        """Add a clip to real .als then move it."""
        notes = [{"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 100}]
        als_add_midi_clip(real_als_tree, 0, 0, 8, notes, name="Move Test", clip_id=9999)

        als_move_clip(real_als_tree, 0, "9999", 64.0)
        s = als_get_structure(real_als_tree)
        clip = next(c for c in s["tracks"][0]["arrangement_clips"] if c["name"] == "Move Test")
        assert clip["position"] == 64.0

    def test_add_and_duplicate_on_real(self, real_als_tree):
        """Add a clip to real .als then duplicate it."""
        notes = [{"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 100}]
        als_add_midi_clip(real_als_tree, 0, 0, 8, notes, name="Dup Test", clip_id=8888)

        als_duplicate_clip(real_als_tree, 0, "8888", 16.0)
        s = als_get_structure(real_als_tree)
        clips = s["tracks"][0]["arrangement_clips"]
        assert len(clips) >= 2
