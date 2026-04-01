"""Arrangement Clip Operations — edit, delete, move, duplicate clips in .als XML.

All operations work on arrangement clips identified by track_index + clip_id.
"""

import copy
from typing import Any

from lxml import etree

from src.als_editor.midi_clip import (
    ALSMidiClipError,
    MidiClipNote,
    _check_overlap,
    _insert_sorted,
    _next_id,
)
from src.shared.logger import get_logger

logger = get_logger(__name__)


def _find_events_and_clip(
    tree: etree._ElementTree,
    track_index: int,
    clip_id: str,
) -> tuple[etree._Element, etree._Element]:
    """Find the Events container and clip element by track index and clip ID.

    Returns:
        (events_element, clip_element)

    Raises:
        ALSMidiClipError: If track or clip not found.
    """
    root = tree.getroot()
    liveset = root.find("LiveSet")
    if liveset is None:
        raise ALSMidiClipError("No LiveSet element found")

    tracks_el = liveset.find("Tracks")
    if tracks_el is None:
        raise ALSMidiClipError("No Tracks element found")

    # Get all regular tracks (Midi + Audio)
    all_tracks = [t for t in tracks_el if t.tag in ("MidiTrack", "AudioTrack")]
    if track_index < 0 or track_index >= len(all_tracks):
        raise ALSMidiClipError(
            f"Track index {track_index} out of range (0-{len(all_tracks) - 1})"
        )

    track_el = all_tracks[track_index]

    # Find Events container
    events_el = None
    for xpath in [
        "DeviceChain/MainSequencer/ClipTimeable/ArrangerAutomation/Events",
        "DeviceChain/MainSequencer/ArrangerAutomation/Events",
    ]:
        events_el = track_el.find(xpath)
        if events_el is not None:
            break

    if events_el is None:
        raise ALSMidiClipError(f"No arrangement events on track {track_index}")

    # Find clip by ID
    clip_el = None
    for el in events_el:
        if el.get("Id") == str(clip_id):
            clip_el = el
            break

    if clip_el is None:
        raise ALSMidiClipError(f"Clip Id={clip_id} not found on track {track_index}")

    return events_el, clip_el


def als_edit_clip(
    tree: etree._ElementTree,
    track_index: int,
    clip_id: str,
    notes: list[dict[str, Any]],
) -> etree._ElementTree:
    """Replace all notes in an arrangement MIDI clip.

    Args:
        tree: lxml ElementTree.
        track_index: Track index (0-based, Midi+Audio tracks).
        clip_id: Clip Id attribute.
        notes: New notes: [{pitch, time, duration, velocity}].

    Returns:
        Modified tree.
    """
    _events_el, clip_el = _find_events_and_clip(tree, track_index, clip_id)

    if "Midi" not in clip_el.tag:
        raise ALSMidiClipError(f"Clip Id={clip_id} is not a MIDI clip")

    # Remove old KeyTracks
    old_kt = clip_el.find("KeyTracks")
    if old_kt is not None:
        clip_el.remove(old_kt)

    # Build new KeyTracks
    parsed_notes = [
        MidiClipNote(
            pitch=n["pitch"],
            time=n.get("time", 0.0),
            duration=n.get("duration", 1.0),
            velocity=n.get("velocity", 100),
        )
        for n in notes
    ]

    key_tracks_el = etree.SubElement(clip_el, "KeyTracks")
    notes_by_pitch: dict[int, list[MidiClipNote]] = {}
    for note in parsed_notes:
        notes_by_pitch.setdefault(note.pitch, []).append(note)

    kt_id_base = int(clip_id) * 100
    for pitch in sorted(notes_by_pitch.keys()):
        kt = etree.SubElement(key_tracks_el, "KeyTrack", Id=str(kt_id_base))
        kt_id_base += 1
        etree.SubElement(kt, "MidiKey", Value=str(pitch))
        notes_el = etree.SubElement(kt, "Notes")
        for note in sorted(notes_by_pitch[pitch], key=lambda n: n.time):
            etree.SubElement(
                notes_el, "MidiNoteEvent",
                Time=str(note.time), Duration=str(note.duration),
                Velocity=str(note.velocity), IsEnabled="true",
            )

    logger.info("Edited clip Id=%s: %d notes", clip_id, len(notes))
    return tree


def als_delete_clip(
    tree: etree._ElementTree,
    track_index: int,
    clip_id: str,
) -> etree._ElementTree:
    """Delete an arrangement clip.

    Args:
        tree: lxml ElementTree.
        track_index: Track index.
        clip_id: Clip Id attribute.

    Returns:
        Modified tree.
    """
    events_el, clip_el = _find_events_and_clip(tree, track_index, clip_id)
    events_el.remove(clip_el)
    logger.info("Deleted clip Id=%s from track %d", clip_id, track_index)
    return tree


def als_move_clip(
    tree: etree._ElementTree,
    track_index: int,
    clip_id: str,
    new_position: float,
) -> etree._ElementTree:
    """Move an arrangement clip to a new position.

    Args:
        tree: lxml ElementTree.
        track_index: Track index.
        clip_id: Clip Id attribute.
        new_position: New start position in beats.

    Returns:
        Modified tree.
    """
    events_el, clip_el = _find_events_and_clip(tree, track_index, clip_id)

    old_position = float(clip_el.get("Time", "0"))
    end_el = clip_el.find("CurrentEnd")
    old_end = float(end_el.get("Value", "0")) if end_el is not None else old_position
    length = old_end - old_position

    # Check overlap at new position (excluding self)
    events_el.remove(clip_el)
    try:
        _check_overlap(events_el, new_position, length)
    except ALSMidiClipError:
        # Restore clip and re-raise
        _insert_sorted(events_el, clip_el, old_position)
        raise

    # Update Time, CurrentStart, CurrentEnd
    clip_el.set("Time", str(new_position))
    start_el = clip_el.find("CurrentStart")
    if start_el is not None:
        start_el.set("Value", str(new_position))
    if end_el is not None:
        end_el.set("Value", str(new_position + length))

    # Re-insert sorted
    _insert_sorted(events_el, clip_el, new_position)

    logger.info("Moved clip Id=%s: %.1f → %.1f", clip_id, old_position, new_position)
    return tree


def als_duplicate_clip(
    tree: etree._ElementTree,
    track_index: int,
    clip_id: str,
    new_position: float,
) -> etree._ElementTree:
    """Duplicate an arrangement clip to a new position.

    Args:
        tree: lxml ElementTree.
        track_index: Track index.
        clip_id: Clip Id attribute.
        new_position: Position for the duplicate in beats.

    Returns:
        Modified tree.
    """
    events_el, clip_el = _find_events_and_clip(tree, track_index, clip_id)

    old_position = float(clip_el.get("Time", "0"))
    end_el = clip_el.find("CurrentEnd")
    old_end = float(end_el.get("Value", "0")) if end_el is not None else old_position
    length = old_end - old_position

    # Check overlap
    _check_overlap(events_el, new_position, length)

    # Deep copy
    new_clip = copy.deepcopy(clip_el)

    # Assign new ID
    root = tree.getroot()
    new_id = _next_id(root)
    new_clip.set("Id", str(new_id))
    new_clip.set("Time", str(new_position))

    # Update CurrentStart/CurrentEnd
    start_el = new_clip.find("CurrentStart")
    if start_el is not None:
        start_el.set("Value", str(new_position))
    end_el_new = new_clip.find("CurrentEnd")
    if end_el_new is not None:
        end_el_new.set("Value", str(new_position + length))

    # Update name
    name_el = new_clip.find("Name")
    if name_el is not None:
        old_name = name_el.get("Value", "")
        name_el.set("Value", f"{old_name} (copy)")

    # Update KeyTrack IDs to avoid duplicates
    for kt in new_clip.iter("KeyTrack"):
        kt.set("Id", str(_next_id(root)))

    # Insert sorted
    _insert_sorted(events_el, new_clip, new_position)

    logger.info(
        "Duplicated clip Id=%s → Id=%d at pos %.1f",
        clip_id, new_id, new_position,
    )
    return tree
