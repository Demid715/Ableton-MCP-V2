"""Tests for Task 13: Save/Reload Workflow + Undo."""

import gzip
import shutil
from pathlib import Path

import pytest

from src.als_editor.midi_clip import als_add_midi_clip
from src.als_editor.parser import als_read, als_write
from src.als_editor.structure import als_get_structure
from src.als_editor.workflow import (
    als_undo,
    backup_rotate,
    get_project_path,
    list_backups,
    save_and_backup,
)

SIMPLE_XML = b"""\
<?xml version="1.0" encoding="UTF-8"?>
<Ableton MajorVersion="5" MinorVersion="11.0.12" SchemaChangeCount="3" Creator="Ableton Live 11.0.12">
    <LiveSet>
        <Tracks>
            <MidiTrack Id="3">
                <Name><EffectiveName Value="Piano"/></Name>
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
        f.write(SIMPLE_XML)
    return path


# ===========================================================================
# Test: get_project_path
# ===========================================================================


class TestGetProjectPath:
    def test_project_path_detection(self, als_file: Path) -> None:
        """Finds .als in directory."""
        result = get_project_path(als_file.parent)
        assert result is not None
        assert result.name == "project.als"

    def test_no_als_in_dir(self, tmp_path: Path) -> None:
        """Returns None if no .als files."""
        assert get_project_path(tmp_path) is None

    def test_none_dir(self) -> None:
        """Returns None for None input."""
        assert get_project_path(None) is None

    def test_most_recent(self, tmp_path: Path) -> None:
        """Returns most recently modified .als."""
        import time

        old = tmp_path / "old.als"
        with gzip.open(old, "wb") as f:
            f.write(SIMPLE_XML)
        time.sleep(0.1)

        new = tmp_path / "new.als"
        with gzip.open(new, "wb") as f:
            f.write(SIMPLE_XML)

        result = get_project_path(tmp_path)
        assert result is not None
        assert result.name == "new.als"

    def test_ignores_backups(self, tmp_path: Path) -> None:
        """Ignores .bak files."""
        als = tmp_path / "project.als"
        with gzip.open(als, "wb") as f:
            f.write(SIMPLE_XML)

        bak = tmp_path / "project.als.bak.1"
        shutil.copy2(als, bak)

        result = get_project_path(tmp_path)
        assert result.name == "project.als"


# ===========================================================================
# Test: backup_rotate
# ===========================================================================


class TestBackupRotate:
    def test_backup_history(self, als_file: Path) -> None:
        """.bak.1 created after first backup."""
        backup_rotate(als_file)
        bak1 = als_file.parent / f"{als_file.name}.bak.1"
        assert bak1.exists()

    def test_backup_rotation(self, als_file: Path) -> None:
        """Multiple backups rotate: .bak.1 → .bak.2."""
        # First backup
        backup_rotate(als_file)
        bak1_size = (als_file.parent / f"{als_file.name}.bak.1").stat().st_size

        # Modify and backup again
        tree = als_read(als_file)
        notes = [{"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 100}]
        als_add_midi_clip(tree, 0, 0, 8, notes)
        als_write(tree, als_file)

        backup_rotate(als_file)

        bak1 = als_file.parent / f"{als_file.name}.bak.1"
        bak2 = als_file.parent / f"{als_file.name}.bak.2"
        assert bak1.exists()
        assert bak2.exists()
        # .bak.2 should be the original (smaller), .bak.1 is the modified one
        assert bak2.stat().st_size == bak1_size

    def test_max_10_backups(self, als_file: Path) -> None:
        """Only keeps up to 10 backups."""
        for _ in range(15):
            backup_rotate(als_file)

        backups = list_backups(als_file)
        indices = [b["index"] for b in backups]
        assert max(indices) <= 10


# ===========================================================================
# Test: als_undo
# ===========================================================================


class TestAlsUndo:
    def test_undo_restores_previous(self, als_file: Path) -> None:
        """Undo restores .bak.1 over current."""
        # Read original
        tree_orig = als_read(als_file)
        orig_tempo_el = tree_orig.find(".//Tempo/Manual")
        assert orig_tempo_el.get("Value") == "120"

        # Backup original
        backup_rotate(als_file)

        # Modify: add clip
        tree = als_read(als_file)
        notes = [{"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 100}]
        als_add_midi_clip(tree, 0, 0, 8, notes, name="Added Clip")
        als_write(tree, als_file)

        # Verify modification
        tree_modified = als_read(als_file)
        s = als_get_structure(tree_modified)
        assert len(s["tracks"][0]["arrangement_clips"]) == 1

        # Undo
        als_undo(als_file)

        # Verify restoration
        tree_restored = als_read(als_file)
        s2 = als_get_structure(tree_restored)
        assert len(s2["tracks"][0]["arrangement_clips"]) == 0

    def test_undo_no_backup_raises(self, als_file: Path) -> None:
        """Undo with no backup raises FileNotFoundError."""
        with pytest.raises(FileNotFoundError, match="No backup"):
            als_undo(als_file)

    def test_undo_creates_redo(self, als_file: Path) -> None:
        """Undo saves current as .bak.0 (redo point)."""
        backup_rotate(als_file)
        als_undo(als_file)

        redo = als_file.parent / f"{als_file.name}.bak.0"
        assert redo.exists()


# ===========================================================================
# Test: save_and_backup
# ===========================================================================


class TestSaveAndBackup:
    def test_save_reload_roundtrip(self, als_file: Path) -> None:
        """Save→edit→save→read round-trip preserves data."""
        tree = als_read(als_file)
        notes = [{"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 100}]
        als_add_midi_clip(tree, 0, 0, 16, notes, name="Round Trip Clip")

        save_and_backup(als_file, tree)

        tree2 = als_read(als_file)
        s = als_get_structure(tree2)
        clips = s["tracks"][0]["arrangement_clips"]
        assert len(clips) == 1
        assert clips[0]["name"] == "Round Trip Clip"

    def test_save_creates_backup(self, als_file: Path) -> None:
        """save_and_backup creates .bak.1."""
        tree = als_read(als_file)
        save_and_backup(als_file, tree)

        bak1 = als_file.parent / f"{als_file.name}.bak.1"
        assert bak1.exists()

    def test_save_new_file_no_backup(self, tmp_path: Path) -> None:
        """Saving to new path doesn't create backup."""
        src = tmp_path / "source.als"
        with gzip.open(src, "wb") as f:
            f.write(SIMPLE_XML)

        tree = als_read(src)
        new_path = tmp_path / "new_project.als"
        save_and_backup(new_path, tree)

        assert new_path.exists()
        bak1 = tmp_path / "new_project.als.bak.1"
        assert not bak1.exists()


# ===========================================================================
# Test: list_backups
# ===========================================================================


class TestListBackups:
    def test_no_backups(self, als_file: Path) -> None:
        """Empty list when no backups."""
        assert list_backups(als_file) == []

    def test_lists_backups(self, als_file: Path) -> None:
        """Lists existing backups."""
        backup_rotate(als_file)
        backup_rotate(als_file)

        backups = list_backups(als_file)
        assert len(backups) == 2
        indices = sorted(b["index"] for b in backups)
        assert indices == [1, 2]
