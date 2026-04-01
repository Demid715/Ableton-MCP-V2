"""Arrangement Automation Editor — create/edit/delete automation envelopes in .als XML.

Automation points are stored as AutomationEnvelope with FloatEvent elements
in the track's ArrangerAutomation section.
"""

from typing import Any

from lxml import etree

from src.als_editor.midi_clip import ALSMidiClipError, _next_id
from src.shared.logger import get_logger

logger = get_logger(__name__)


def _find_track(
    tree: etree._ElementTree, track_index: int,
) -> etree._Element:
    """Find track element by index (Midi + Audio tracks)."""
    root = tree.getroot()
    liveset = root.find("LiveSet")
    if liveset is None:
        raise ALSMidiClipError("No LiveSet element found")
    tracks_el = liveset.find("Tracks")
    if tracks_el is None:
        raise ALSMidiClipError("No Tracks element found")

    all_tracks = [t for t in tracks_el if t.tag in ("MidiTrack", "AudioTrack", "ReturnTrack")]
    if track_index < 0 or track_index >= len(all_tracks):
        raise ALSMidiClipError(
            f"Track index {track_index} out of range (0-{len(all_tracks) - 1})"
        )
    return all_tracks[track_index]


def _find_automation_envelopes(track_el: etree._Element) -> etree._Element:
    """Find or create AutomationEnvelopes container on a track.

    Ableton XML structure:
    <MidiTrack>
        <AutomationEnvelopes>
            <Envelopes>
                <AutomationEnvelope Id="...">
                    <EnvelopeTarget>
                        <PointeeId Value="..."/>  <!-- parameter ID -->
                    </EnvelopeTarget>
                    <Automation>
                        <Events>
                            <FloatEvent Id="..." Time="..." Value="..."/>
                        </Events>
                    </Automation>
                </AutomationEnvelope>
            </Envelopes>
        </AutomationEnvelopes>
    """
    auto_env = track_el.find("AutomationEnvelopes")
    if auto_env is None:
        auto_env = etree.SubElement(track_el, "AutomationEnvelopes")

    envelopes = auto_env.find("Envelopes")
    if envelopes is None:
        envelopes = etree.SubElement(auto_env, "Envelopes")

    return envelopes


def _find_envelope_by_param(
    envelopes: etree._Element, param_name: str,
) -> etree._Element | None:
    """Find an existing automation envelope by parameter name tag."""
    for env in envelopes:
        target = env.find("EnvelopeTarget")
        if target is not None:
            name_el = target.find("ParamName")
            if name_el is not None and name_el.get("Value") == param_name:
                return env
    return None


def als_add_automation(
    tree: etree._ElementTree,
    track_index: int,
    param_name: str,
    points: list[tuple[float, float]],
    pointee_id: int | None = None,
) -> etree._ElementTree:
    """Create an automation envelope on a track parameter.

    Args:
        tree: lxml ElementTree.
        track_index: Track index (0-based).
        param_name: Parameter name (e.g. "Volume", "Pan", "EQ Eight Frequency").
        points: List of (time, value) tuples. Value 0.0-1.0 normalized.
        pointee_id: Ableton internal parameter ID (auto-generated if None).

    Returns:
        Modified tree.

    Raises:
        ALSMidiClipError: If track not found.
    """
    track_el = _find_track(tree, track_index)
    envelopes = _find_automation_envelopes(track_el)

    # Check if envelope already exists for this param
    existing = _find_envelope_by_param(envelopes, param_name)
    if existing is not None:
        raise ALSMidiClipError(
            f"Automation for '{param_name}' already exists on track {track_index}. "
            "Use als_edit_automation to modify."
        )

    root = tree.getroot()
    env_id = _next_id(root)
    if pointee_id is None:
        pointee_id = env_id + 1000

    # Build envelope XML
    env_el = etree.SubElement(envelopes, "AutomationEnvelope", Id=str(env_id))

    target = etree.SubElement(env_el, "EnvelopeTarget")
    etree.SubElement(target, "PointeeId", Value=str(pointee_id))
    etree.SubElement(target, "ParamName", Value=param_name)

    automation = etree.SubElement(env_el, "Automation")
    events = etree.SubElement(automation, "Events")

    for i, (time, value) in enumerate(sorted(points, key=lambda p: p[0])):
        event_id = env_id * 100 + i
        etree.SubElement(
            events, "FloatEvent",
            Id=str(event_id), Time=str(time), Value=str(value),
        )

    logger.info(
        "Added automation '%s' on track %d: %d points",
        param_name, track_index, len(points),
    )
    return tree


def als_edit_automation(
    tree: etree._ElementTree,
    track_index: int,
    param_name: str,
    points: list[tuple[float, float]],
) -> etree._ElementTree:
    """Replace automation points for an existing envelope.

    Args:
        tree: lxml ElementTree.
        track_index: Track index.
        param_name: Parameter name to edit.
        points: New (time, value) points.

    Returns:
        Modified tree.
    """
    track_el = _find_track(tree, track_index)
    envelopes = _find_automation_envelopes(track_el)

    env_el = _find_envelope_by_param(envelopes, param_name)
    if env_el is None:
        raise ALSMidiClipError(
            f"No automation for '{param_name}' on track {track_index}"
        )

    # Find or create Events
    automation = env_el.find("Automation")
    if automation is None:
        automation = etree.SubElement(env_el, "Automation")

    old_events = automation.find("Events")
    if old_events is not None:
        automation.remove(old_events)

    events = etree.SubElement(automation, "Events")
    root = tree.getroot()
    base_id = _next_id(root)

    for i, (time, value) in enumerate(sorted(points, key=lambda p: p[0])):
        etree.SubElement(
            events, "FloatEvent",
            Id=str(base_id + i), Time=str(time), Value=str(value),
        )

    logger.info(
        "Edited automation '%s' on track %d: %d points",
        param_name, track_index, len(points),
    )
    return tree


def als_delete_automation(
    tree: etree._ElementTree,
    track_index: int,
    param_name: str,
) -> etree._ElementTree:
    """Delete an automation envelope from a track.

    Args:
        tree: lxml ElementTree.
        track_index: Track index.
        param_name: Parameter name to delete.

    Returns:
        Modified tree.
    """
    track_el = _find_track(tree, track_index)
    envelopes = _find_automation_envelopes(track_el)

    env_el = _find_envelope_by_param(envelopes, param_name)
    if env_el is None:
        raise ALSMidiClipError(
            f"No automation for '{param_name}' on track {track_index}"
        )

    envelopes.remove(env_el)

    logger.info("Deleted automation '%s' from track %d", param_name, track_index)
    return tree


def als_get_automation(
    tree: etree._ElementTree,
    track_index: int,
    param_name: str,
) -> list[dict[str, Any]]:
    """Get automation points for a parameter.

    Args:
        tree: lxml ElementTree.
        track_index: Track index.
        param_name: Parameter name.

    Returns:
        List of {"time": float, "value": float} dicts.
    """
    track_el = _find_track(tree, track_index)
    envelopes = _find_automation_envelopes(track_el)

    env_el = _find_envelope_by_param(envelopes, param_name)
    if env_el is None:
        return []

    points: list[dict[str, Any]] = []
    events = env_el.find("Automation/Events")
    if events is not None:
        for ev in events:
            if ev.tag == "FloatEvent":
                points.append({
                    "time": float(ev.get("Time", "0")),
                    "value": float(ev.get("Value", "0")),
                })

    return sorted(points, key=lambda p: p["time"])


def als_list_automations(
    tree: etree._ElementTree,
    track_index: int,
) -> list[dict[str, Any]]:
    """List all automation envelopes on a track.

    Returns:
        List of {"param_name": str, "point_count": int} dicts.
    """
    track_el = _find_track(tree, track_index)
    envelopes = _find_automation_envelopes(track_el)

    result: list[dict[str, Any]] = []
    for env in envelopes:
        target = env.find("EnvelopeTarget")
        if target is None:
            continue
        name_el = target.find("ParamName")
        param_name = name_el.get("Value", "") if name_el is not None else ""

        events = env.find("Automation/Events")
        count = len(events) if events is not None else 0

        result.append({"param_name": param_name, "point_count": count})

    return result
