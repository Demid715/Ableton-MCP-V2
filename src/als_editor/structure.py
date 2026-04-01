"""ALS Structure Reader — extract full project structure from .als XML DOM.

Reads: tracks (Midi/Audio/Return/Master), clips (position, length, name),
devices (name, type, param count), tempo, time signature.
"""

from typing import Any

from lxml import etree

from src.shared.logger import get_logger

logger = get_logger(__name__)


def als_get_structure(tree: etree._ElementTree) -> dict[str, Any]:
    """Read the full project structure from an .als DOM.

    Args:
        tree: lxml ElementTree from als_read().

    Returns:
        Dict with keys: tempo, time_signature, tracks, master_track.
        Each track has: id, name, type, clips, devices, color.
    """
    root = tree.getroot()
    liveset = root.find("LiveSet")
    if liveset is None:
        return {"error": "No LiveSet element found"}

    structure: dict[str, Any] = {
        "tempo": _read_tempo(liveset),
        "time_signature": _read_time_signature(liveset),
        "tracks": [],
        "master_track": None,
    }

    # Regular tracks (Midi, Audio)
    tracks_el = liveset.find("Tracks")
    if tracks_el is not None:
        for track_el in tracks_el:
            track_info = _read_track(track_el)
            if track_info is not None:
                structure["tracks"].append(track_info)

    # Return tracks
    # In Ableton XML, return tracks are inside <Tracks> with tag "ReturnTrack"
    # They're already handled above since we iterate all children of <Tracks>

    # Master track
    master_el = liveset.find("MasterTrack")
    if master_el is not None:
        structure["master_track"] = _read_track(master_el)

    logger.info(
        "Structure: %d tracks, tempo=%.1f",
        len(structure["tracks"]),
        structure["tempo"],
    )
    return structure


def _read_tempo(liveset: etree._Element) -> float:
    """Extract tempo (BPM) from LiveSet."""
    # Path: LiveSet/MasterTrack/DeviceChain/Mixer/Tempo/Manual/@Value
    # OR: LiveSet/Transport/Tempo/Manual/@Value (older format)
    for xpath in [
        "MasterTrack/DeviceChain/Mixer/Tempo/Manual",
        "Transport/Tempo/Manual",
    ]:
        el = liveset.find(xpath)
        if el is not None:
            val = el.get("Value")
            if val is not None:
                try:
                    return float(val)
                except ValueError:
                    pass
    return 120.0  # default


def _read_time_signature(liveset: etree._Element) -> dict[str, int]:
    """Extract time signature from LiveSet."""
    result = {"numerator": 4, "denominator": 4}

    for xpath_num, xpath_den in [
        (
            "MasterTrack/DeviceChain/Mixer/TimeSignature/TimeSignatures/RemoteableTimeSignature/Numerator",
            "MasterTrack/DeviceChain/Mixer/TimeSignature/TimeSignatures/RemoteableTimeSignature/Denominator",
        ),
        (
            "Transport/TimeSignature/Numerator",
            "Transport/TimeSignature/Denominator",
        ),
    ]:
        num_el = liveset.find(xpath_num)
        den_el = liveset.find(xpath_den)
        if num_el is not None:
            val = num_el.get("Value")
            if val is not None:
                result["numerator"] = int(val)
        if den_el is not None:
            val = den_el.get("Value")
            if val is not None:
                result["denominator"] = int(val)
        if num_el is not None or den_el is not None:
            break

    return result


def _read_track(track_el: etree._Element) -> dict[str, Any] | None:
    """Read a single track element (MidiTrack, AudioTrack, ReturnTrack, MasterTrack)."""
    tag = track_el.tag
    track_type_map = {
        "MidiTrack": "midi",
        "AudioTrack": "audio",
        "ReturnTrack": "return",
        "MasterTrack": "master",
    }
    track_type = track_type_map.get(tag)
    if track_type is None:
        return None

    track_id = track_el.get("Id", "")

    # Name
    name = _get_effective_name(track_el)

    # Color
    color_el = track_el.find("ColorIndex")
    color = int(color_el.get("Value", "-1")) if color_el is not None else -1

    # Devices
    devices = _read_devices(track_el)

    # Clips (arrangement + session)
    arrangement_clips = _read_arrangement_clips(track_el)
    session_clips = _read_session_clips(track_el)

    return {
        "id": track_id,
        "name": name,
        "type": track_type,
        "color": color,
        "devices": devices,
        "arrangement_clips": arrangement_clips,
        "session_clips": session_clips,
    }


def _get_effective_name(el: etree._Element) -> str:
    """Get EffectiveName or UserName from a track/device element."""
    for xpath in ["Name/EffectiveName", "Name/UserName"]:
        name_el = el.find(xpath)
        if name_el is not None:
            val: str = name_el.get("Value", "") or ""
            if val:
                return val
    return ""


def _read_devices(track_el: etree._Element) -> list[dict[str, Any]]:
    """Read devices from a track's DeviceChain."""
    devices = []
    # DeviceChain/DeviceChain/Devices/* (nested DeviceChain in Ableton XML)
    for devices_container_xpath in [
        "DeviceChain/DeviceChain/Devices",
        "DeviceChain/Devices",
    ]:
        devices_el = track_el.find(devices_container_xpath)
        if devices_el is not None:
            for dev_el in devices_el:
                dev_info = _read_single_device(dev_el)
                if dev_info is not None:
                    devices.append(dev_info)
            break  # use first found
    return devices


def _read_single_device(dev_el: etree._Element) -> dict[str, Any] | None:
    """Read a single device element."""
    tag = dev_el.tag
    if tag is None:
        return None

    dev_id = dev_el.get("Id", "")
    name = _get_effective_name(dev_el)
    if not name:
        # Fallback: use tag name
        name = tag

    # Count parameters
    param_count = 0
    for params_xpath in [
        "ParameterList",
        "Parameters",
    ]:
        params_el = dev_el.find(params_xpath)
        if params_el is not None:
            param_count = len(params_el)
            break

    # Check if it's on/enabled
    on_el = dev_el.find("On/Manual")
    is_enabled = True
    if on_el is not None:
        is_enabled = on_el.get("Value", "true").lower() == "true"

    return {
        "id": dev_id,
        "name": name,
        "type": tag,
        "param_count": param_count,
        "is_enabled": is_enabled,
    }


def _read_arrangement_clips(track_el: etree._Element) -> list[dict[str, Any]]:
    """Read arrangement clips from a track."""
    clips = []
    # Path: DeviceChain/MainSequencer/ArrangerAutomation/Events/*
    # OR: DeviceChain/MainSequencer/Sample/ArrangerAutomation/Events/*
    for events_xpath in [
        "DeviceChain/MainSequencer/ClipTimeable/ArrangerAutomation/Events",
        "DeviceChain/MainSequencer/ArrangerAutomation/Events",
    ]:
        events_el = track_el.find(events_xpath)
        if events_el is not None:
            for clip_el in events_el:
                clip_info = _read_clip_element(clip_el)
                if clip_info is not None:
                    clips.append(clip_info)
            break
    return clips


def _read_session_clips(track_el: etree._Element) -> list[dict[str, Any]]:
    """Read session clips from clip slots."""
    clips: list[dict[str, Any]] = []
    clip_slots_el = track_el.find("DeviceChain/MainSequencer/ClipSlotList")
    if clip_slots_el is None:
        return clips

    for slot_idx, slot_el in enumerate(clip_slots_el):
        # Each ClipSlot may contain a ClipSlot/Value with a clip element inside
        value_el = slot_el.find("ClipSlot/Value")
        clip_el = None
        if value_el is not None:
            # The actual clip (MidiClip/AudioClip) is a child of <Value>
            for child in value_el:
                if "Clip" in child.tag:
                    clip_el = child
                    break
        if clip_el is None:
            # Try direct children of slot
            for child in slot_el:
                if "Clip" in child.tag:
                    clip_el = child
                    break
        if clip_el is not None:
            clip_info = _read_clip_element(clip_el)
            if clip_info is not None:
                clip_info["slot_index"] = slot_idx
                clips.append(clip_info)

    return clips


def _read_clip_element(clip_el: etree._Element) -> dict[str, Any] | None:
    """Read a single clip element (MidiClip or AudioClip)."""
    tag = clip_el.tag
    if tag is None:
        return None

    clip_id = clip_el.get("Id", "")
    time = float(clip_el.get("Time", "0"))

    # Name
    name = ""
    name_el = clip_el.find("Name")
    if name_el is not None:
        val = name_el.get("Value", "")
        if val:
            name = val

    # CurrentEnd = length (in beats from start)
    length = 0.0
    end_el = clip_el.find("CurrentEnd")
    if end_el is not None:
        end_val = end_el.get("Value")
        if end_val is not None:
            length = float(end_val) - time

    # CurrentStart
    start = time
    start_el = clip_el.find("CurrentStart")
    if start_el is not None:
        start_val = start_el.get("Value")
        if start_val is not None:
            start = float(start_val)

    # Is MIDI or Audio
    is_midi = "Midi" in tag
    is_audio = "Audio" in tag

    return {
        "id": clip_id,
        "name": name,
        "position": time,
        "start": start,
        "length": length,
        "type": "midi" if is_midi else ("audio" if is_audio else tag),
        "is_midi": is_midi,
        "is_audio": is_audio,
    }
