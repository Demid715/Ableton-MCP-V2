"""Arrangement MIDI Clip Creator — create MIDI clips in Arrangement View via XML.

Adds MidiClip elements to ArrangerAutomation/Events in the .als DOM.
Notes use MidiNoteEvent format with KeyTracks (one per pitch).
"""

from typing import Any

from lxml import etree

from src.shared.logger import get_logger

logger = get_logger(__name__)


class MidiClipNote:
    """A single MIDI note for arrangement clips."""

    __slots__ = ("pitch", "time", "duration", "velocity")

    def __init__(self, pitch: int, time: float, duration: float, velocity: int = 100) -> None:
        self.pitch = max(0, min(127, pitch))
        self.time = max(0.0, time)
        self.duration = max(0.01, duration)
        self.velocity = max(1, min(127, velocity))


class ALSMidiClipError(Exception):
    """Error during MIDI clip creation."""


def als_add_midi_clip(
    tree: etree._ElementTree,
    track_index: int,
    position: float,
    length: float,
    notes: list[dict[str, Any]],
    name: str = "",
    clip_id: int | None = None,
) -> etree._ElementTree:
    """Add a MIDI clip to Arrangement View on a track.

    Args:
        tree: lxml ElementTree from als_read().
        track_index: Track index (0-based, within MidiTrack elements).
        position: Start position in beats.
        length: Clip length in beats.
        notes: List of note dicts: {pitch, time, duration, velocity}.
            time is relative to clip start (0.0 = start of clip).
        name: Clip name (optional).
        clip_id: Explicit clip ID (auto-generated if None).

    Returns:
        Modified tree.

    Raises:
        ALSMidiClipError: If track not found, overlap detected, or invalid data.
    """
    root = tree.getroot()
    liveset = root.find("LiveSet")
    if liveset is None:
        raise ALSMidiClipError("No LiveSet element found")

    tracks_el = liveset.find("Tracks")
    if tracks_el is None:
        raise ALSMidiClipError("No Tracks element found")

    # Find MIDI tracks
    midi_tracks = [t for t in tracks_el if t.tag == "MidiTrack"]
    if track_index < 0 or track_index >= len(midi_tracks):
        raise ALSMidiClipError(
            f"Track index {track_index} out of range (0-{len(midi_tracks) - 1})"
        )

    track_el = midi_tracks[track_index]

    # Find or create ArrangerAutomation/Events container
    events_el = _ensure_arranger_events(track_el)

    # Check for overlaps with existing clips
    _check_overlap(events_el, position, length)

    # Generate clip ID
    if clip_id is None:
        clip_id = _next_id(root)

    # Parse notes
    parsed_notes = [
        MidiClipNote(
            pitch=n["pitch"],
            time=n.get("time", 0.0),
            duration=n.get("duration", 1.0),
            velocity=n.get("velocity", 100),
        )
        for n in notes
    ]

    # Build MidiClip XML
    clip_el = _build_midi_clip_xml(
        clip_id=clip_id,
        position=position,
        length=length,
        notes=parsed_notes,
        name=name or f"MIDI Clip {clip_id}",
    )

    # Insert into Events (maintain sorted order by Time)
    _insert_sorted(events_el, clip_el, position)

    logger.info(
        "Added MIDI clip: track=%d pos=%.1f len=%.1f notes=%d id=%d",
        track_index, position, length, len(notes), clip_id,
    )
    return tree


def _ensure_arranger_events(track_el: etree._Element) -> etree._Element:
    """Find or create the ArrangerAutomation/Events container."""
    for xpath in [
        "DeviceChain/MainSequencer/ClipTimeable/ArrangerAutomation/Events",
        "DeviceChain/MainSequencer/ArrangerAutomation/Events",
    ]:
        el = track_el.find(xpath)
        if el is not None:
            return el

    # Create the path if it doesn't exist
    device_chain = track_el.find("DeviceChain")
    if device_chain is None:
        device_chain = etree.SubElement(track_el, "DeviceChain")

    main_seq = device_chain.find("MainSequencer")
    if main_seq is None:
        main_seq = etree.SubElement(device_chain, "MainSequencer")

    clip_timeable = main_seq.find("ClipTimeable")
    if clip_timeable is None:
        clip_timeable = etree.SubElement(main_seq, "ClipTimeable")

    arranger = clip_timeable.find("ArrangerAutomation")
    if arranger is None:
        arranger = etree.SubElement(clip_timeable, "ArrangerAutomation")

    events = arranger.find("Events")
    if events is None:
        events = etree.SubElement(arranger, "Events")

    return events


def _check_overlap(
    events_el: etree._Element, position: float, length: float,
) -> None:
    """Check if a new clip would overlap existing clips."""
    new_start = position
    new_end = position + length

    for clip_el in events_el:
        existing_start = float(clip_el.get("Time", "0"))
        end_el = clip_el.find("CurrentEnd")
        if end_el is not None:
            existing_end = float(end_el.get("Value", "0"))
        else:
            existing_end = existing_start

        # Overlap check: not (new_end <= existing_start or new_start >= existing_end)
        if new_start < existing_end and new_end > existing_start:
            raise ALSMidiClipError(
                f"Clip overlap: new [{new_start}-{new_end}] "
                f"conflicts with existing [{existing_start}-{existing_end}]"
            )


def _next_id(root: etree._Element) -> int:
    """Find the next available Id across all elements."""
    max_id = 0
    for el in root.iter():
        id_val = el.get("Id")
        if id_val is not None:
            try:
                max_id = max(max_id, int(id_val))
            except ValueError:
                pass
    return max_id + 1


def _insert_sorted(
    events_el: etree._Element, clip_el: etree._Element, position: float,
) -> None:
    """Insert clip element into Events maintaining Time-sorted order."""
    insert_idx = len(events_el)
    for i, existing in enumerate(events_el):
        existing_time = float(existing.get("Time", "0"))
        if existing_time > position:
            insert_idx = i
            break
    events_el.insert(insert_idx, clip_el)


def _build_midi_clip_xml(
    clip_id: int,
    position: float,
    length: float,
    notes: list[MidiClipNote],
    name: str,
) -> etree._Element:
    """Build a MidiClip XML element with KeyTracks and notes.

    Ableton 11 MidiClip structure:
    <MidiClip Id="N" Time="pos">
        <Name Value="..."/>
        <CurrentStart Value="pos"/>
        <CurrentEnd Value="pos+length"/>
        <Loop>
            <LoopStart Value="0"/>
            <LoopEnd Value="length"/>
            <StartRelative Value="0"/>
            <LoopOn Value="true"/>
        </Loop>
        <KeyTracks>
            <KeyTrack Id="...">
                <MidiKey Value="pitch"/>
                <Notes>
                    <MidiNoteEvent Time="t" Duration="d" Velocity="v" IsEnabled="true"/>
                </Notes>
            </KeyTrack>
        </KeyTracks>
    </MidiClip>
    """
    clip = etree.Element("MidiClip", Id=str(clip_id), Time=str(position))

    # Name
    etree.SubElement(clip, "Name", Value=name)

    # Time bounds
    etree.SubElement(clip, "CurrentStart", Value=str(position))
    etree.SubElement(clip, "CurrentEnd", Value=str(position + length))

    # Loop (required for Ableton to play the clip)
    loop = etree.SubElement(clip, "Loop")
    etree.SubElement(loop, "LoopStart", Value="0")
    etree.SubElement(loop, "LoopEnd", Value=str(length))
    etree.SubElement(loop, "StartRelative", Value="0")
    etree.SubElement(loop, "LoopOn", Value="true")

    # IsWarped (for arrangement clips)
    etree.SubElement(clip, "IsWarped", Value="true")

    # KeyTracks — group notes by pitch
    key_tracks_el = etree.SubElement(clip, "KeyTracks")

    notes_by_pitch: dict[int, list[MidiClipNote]] = {}
    for note in notes:
        notes_by_pitch.setdefault(note.pitch, []).append(note)

    kt_id = clip_id * 100  # generate unique IDs for KeyTrack elements
    for pitch in sorted(notes_by_pitch.keys()):
        kt = etree.SubElement(key_tracks_el, "KeyTrack", Id=str(kt_id))
        kt_id += 1

        # MidiKey
        etree.SubElement(kt, "MidiKey", Value=str(pitch))

        # Notes
        notes_el = etree.SubElement(kt, "Notes")
        for note in sorted(notes_by_pitch[pitch], key=lambda n: n.time):
            etree.SubElement(
                notes_el,
                "MidiNoteEvent",
                Time=str(note.time),
                Duration=str(note.duration),
                Velocity=str(note.velocity),
                IsEnabled="true",
            )

    return clip
