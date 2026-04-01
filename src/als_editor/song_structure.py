"""Song Structure Helpers — markers, loop region, device insertion in .als XML.

Ableton 11 XML structure for markers:
<LiveSet>
    <Locators>
        <Locators>
            <Locator Id="N">
                <Time Value="pos"/>
                <Name Value="Intro"/>
            </Locator>
        </Locators>
    </Locators>

Loop region:
<LiveSet>
    <Transport>
        <LoopOn Value="true"/>
        <LoopStart Value="0"/>
        <LoopLength Value="32"/>
    </Transport>
"""

from typing import Any

from lxml import etree

from src.als_editor.midi_clip import ALSMidiClipError, _next_id
from src.shared.logger import get_logger

logger = get_logger(__name__)


def _get_liveset(tree: etree._ElementTree) -> etree._Element:
    """Get LiveSet element or raise."""
    root = tree.getroot()
    liveset = root.find("LiveSet")
    if liveset is None:
        raise ALSMidiClipError("No LiveSet element found")
    return liveset


# ---------------------------------------------------------------------------
# Markers (Locators)
# ---------------------------------------------------------------------------


def als_set_markers(
    tree: etree._ElementTree,
    markers: list[dict[str, Any]],
) -> etree._ElementTree:
    """Set arrangement markers (Locators) in the .als.

    Args:
        tree: lxml ElementTree.
        markers: List of {"name": str, "time": float} dicts.

    Returns:
        Modified tree.
    """
    liveset = _get_liveset(tree)
    root = tree.getroot()

    # Find or create Locators container (double nesting in Ableton XML)
    locators_outer = liveset.find("Locators")
    if locators_outer is None:
        locators_outer = etree.SubElement(liveset, "Locators")

    locators_inner = locators_outer.find("Locators")
    if locators_inner is None:
        locators_inner = etree.SubElement(locators_outer, "Locators")

    # Remove existing locators
    for loc in list(locators_inner):
        locators_inner.remove(loc)

    # Add new markers sorted by time
    for marker in sorted(markers, key=lambda m: m["time"]):
        loc_id = _next_id(root)
        loc = etree.SubElement(locators_inner, "Locator", Id=str(loc_id))
        etree.SubElement(loc, "Time", Value=str(marker["time"]))
        etree.SubElement(loc, "Name", Value=marker["name"])

    logger.info("Set %d markers", len(markers))
    return tree


def als_get_markers(
    tree: etree._ElementTree,
) -> list[dict[str, Any]]:
    """Get all arrangement markers.

    Returns:
        List of {"name": str, "time": float} dicts sorted by time.
    """
    liveset = _get_liveset(tree)
    locators_inner = liveset.find("Locators/Locators")
    if locators_inner is None:
        return []

    result: list[dict[str, Any]] = []
    for loc in locators_inner:
        if loc.tag != "Locator":
            continue
        name_el = loc.find("Name")
        time_el = loc.find("Time")
        result.append({
            "name": name_el.get("Value", "") if name_el is not None else "",
            "time": float(time_el.get("Value", "0")) if time_el is not None else 0.0,
        })

    return sorted(result, key=lambda m: m["time"])


# ---------------------------------------------------------------------------
# Loop Region
# ---------------------------------------------------------------------------


def als_set_loop(
    tree: etree._ElementTree,
    start: float,
    length: float,
    enabled: bool = True,
) -> etree._ElementTree:
    """Set the arrangement loop region.

    Args:
        tree: lxml ElementTree.
        start: Loop start position in beats.
        length: Loop length in beats.
        enabled: Whether loop is on.

    Returns:
        Modified tree.
    """
    liveset = _get_liveset(tree)

    transport = liveset.find("Transport")
    if transport is None:
        transport = etree.SubElement(liveset, "Transport")

    # Set or update LoopOn
    loop_on = transport.find("LoopOn")
    if loop_on is None:
        etree.SubElement(transport, "LoopOn", Value=str(enabled).lower())
    else:
        loop_on.set("Value", str(enabled).lower())

    # Set or update LoopStart
    loop_start = transport.find("LoopStart")
    if loop_start is None:
        etree.SubElement(transport, "LoopStart", Value=str(start))
    else:
        loop_start.set("Value", str(start))

    # Set or update LoopLength
    loop_length = transport.find("LoopLength")
    if loop_length is None:
        etree.SubElement(transport, "LoopLength", Value=str(length))
    else:
        loop_length.set("Value", str(length))

    logger.info("Set loop: start=%.1f length=%.1f enabled=%s", start, length, enabled)
    return tree


def als_get_loop(
    tree: etree._ElementTree,
) -> dict[str, Any]:
    """Get the arrangement loop region.

    Returns:
        {"start": float, "length": float, "enabled": bool}
    """
    liveset = _get_liveset(tree)
    transport = liveset.find("Transport")
    if transport is None:
        return {"start": 0.0, "length": 0.0, "enabled": False}

    loop_on = transport.find("LoopOn")
    loop_start = transport.find("LoopStart")
    loop_length = transport.find("LoopLength")

    return {
        "start": float(loop_start.get("Value", "0")) if loop_start is not None else 0.0,
        "length": float(loop_length.get("Value", "0")) if loop_length is not None else 0.0,
        "enabled": (loop_on.get("Value", "false") == "true") if loop_on is not None else False,
    }


# ---------------------------------------------------------------------------
# Device insertion (XML-level)
# ---------------------------------------------------------------------------


def als_add_device(
    tree: etree._ElementTree,
    track_index: int,
    device_name: str,
    device_type: str = "AudioEffectDevice",
) -> etree._ElementTree:
    """Add a placeholder device to a track's DeviceChain in XML.

    This creates a minimal device element. Ableton will populate
    the device's parameters when the project is loaded.

    Args:
        tree: lxml ElementTree.
        track_index: Track index (0-based, Midi+Audio+Return).
        device_name: Display name of the device.
        device_type: XML tag — "AudioEffectDevice", "MidiEffectDevice",
                     "InstrumentDevice", "PluginDevice".

    Returns:
        Modified tree.
    """
    liveset = _get_liveset(tree)
    root = tree.getroot()

    tracks_el = liveset.find("Tracks")
    if tracks_el is None:
        raise ALSMidiClipError("No Tracks element found")

    all_tracks = [t for t in tracks_el if t.tag in ("MidiTrack", "AudioTrack", "ReturnTrack")]
    if track_index < 0 or track_index >= len(all_tracks):
        raise ALSMidiClipError(
            f"Track index {track_index} out of range (0-{len(all_tracks) - 1})"
        )

    track_el = all_tracks[track_index]

    # Find or create DeviceChain/Devices
    device_chain = track_el.find("DeviceChain")
    if device_chain is None:
        device_chain = etree.SubElement(track_el, "DeviceChain")

    # Devices can be under DeviceChain/DeviceChain/Devices or DeviceChain/Devices
    devices = device_chain.find("DeviceChain/Devices")
    if devices is None:
        devices = device_chain.find("Devices")
    if devices is None:
        inner_chain = device_chain.find("DeviceChain")
        if inner_chain is None:
            inner_chain = etree.SubElement(device_chain, "DeviceChain")
        devices = etree.SubElement(inner_chain, "Devices")

    device_id = _next_id(root)
    device_el = etree.SubElement(devices, device_type, Id=str(device_id))
    etree.SubElement(device_el, "LomId", Value="0")
    etree.SubElement(device_el, "IsOn", Value="true")
    etree.SubElement(device_el, "Name", Value=device_name)

    logger.info("Added device '%s' (%s) on track %d", device_name, device_type, track_index)
    return tree


def als_list_devices(
    tree: etree._ElementTree,
    track_index: int,
) -> list[dict[str, Any]]:
    """List devices on a track.

    Returns:
        List of {"id": str, "name": str, "type": str, "enabled": bool}.
    """
    liveset = _get_liveset(tree)

    tracks_el = liveset.find("Tracks")
    if tracks_el is None:
        return []

    all_tracks = [t for t in tracks_el if t.tag in ("MidiTrack", "AudioTrack", "ReturnTrack")]
    if track_index < 0 or track_index >= len(all_tracks):
        raise ALSMidiClipError(
            f"Track index {track_index} out of range (0-{len(all_tracks) - 1})"
        )

    track_el = all_tracks[track_index]

    # Search in multiple possible locations
    devices_el = None
    for xpath in [
        "DeviceChain/DeviceChain/Devices",
        "DeviceChain/Devices",
    ]:
        devices_el = track_el.find(xpath)
        if devices_el is not None:
            break

    if devices_el is None:
        return []

    result: list[dict[str, Any]] = []
    for dev in devices_el:
        name_el = dev.find("Name")
        is_on = dev.find("IsOn")
        result.append({
            "id": dev.get("Id", ""),
            "name": name_el.get("Value", "") if name_el is not None else dev.tag,
            "type": dev.tag,
            "enabled": (is_on.get("Value", "true") == "true") if is_on is not None else True,
        })

    return result
