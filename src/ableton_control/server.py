"""Ableton Control MCP Server — FastMCP with OSC transport tools.

Combines all modules (transport, tracks, devices, clips, scenes, mixer, MIDI generator)
into a single MCP server accessible via stdio transport.
"""

from typing import Any

from mcp.server.fastmcp import FastMCP

from src.ableton_control.browser_manager import BrowserManager
from src.ableton_control.clip_manager import ClipManager, MidiNote
from src.ableton_control.device_manager import DeviceManager
from src.ableton_control.midi_generator import (
    generate_bass_line,
    generate_chord_progression,
    generate_chord_voicing,
    generate_drum_pattern,
    generate_melody,
)
from src.ableton_control.midi_generator import (
    get_progression_chords as _get_progression_chords,
)
from src.ableton_control.midi_generator import (
    list_progressions as _list_progressions,
)
from src.ableton_control.mixer import Mixer
from src.ableton_control.osc_client import AbletonOSCClient
from src.ableton_control.track_manager import TrackManager
from src.ableton_control.transport import TransportController
from src.shared.config import load_config
from src.shared.logger import get_logger

logger = get_logger(__name__)

# --- Server & modules init ---

mcp = FastMCP("Ableton Control")

_config = load_config()
_osc = AbletonOSCClient(_config.osc)
_transport = TransportController(_osc)
_tracks = TrackManager(_osc)
_devices = DeviceManager(_osc)
_clips = ClipManager(_osc)
_mixer = Mixer(_osc)
_browser = BrowserManager(_osc)


async def _safe(coro: Any) -> Any:
    """Wrap OSC calls with error handling — server never crashes."""
    try:
        return await coro
    except TimeoutError:
        return {"error": "Ableton not responding. Is AbletonOSC running?"}
    except Exception as e:
        logger.error("Tool error: %s", e)
        return {"error": str(e)}


# ──────────────────────── Transport ────────────────────────


@mcp.tool()
async def transport_play() -> Any:
    """Start playback in Ableton Live."""
    result = await _safe(_transport.play())
    return result if isinstance(result, dict) else "Playing"


@mcp.tool()
async def transport_stop() -> Any:
    """Stop playback in Ableton Live."""
    result = await _safe(_transport.stop())
    return result if isinstance(result, dict) else "Stopped"


@mcp.tool()
async def transport_record() -> Any:
    """Start recording in Ableton Live."""
    result = await _safe(_transport.record())
    return result if isinstance(result, dict) else "Recording"


@mcp.tool()
async def stop_record() -> Any:
    """Stop recording in Ableton Live (keeps playback running)."""
    result = await _safe(_transport.stop_record())
    return result if isinstance(result, dict) else "Recording stopped"


@mcp.tool()
async def set_tempo(bpm: float) -> Any:
    """Set the tempo (BPM) in Ableton Live. Range: 20–999."""
    result = await _safe(_transport.set_tempo(bpm))
    return result if isinstance(result, dict) else f"Tempo set to {bpm} BPM"


@mcp.tool()
async def set_time_signature(numerator: int, denominator: int) -> Any:
    """Set time signature (e.g., 4/4, 3/4, 6/8)."""
    result = await _safe(_transport.set_time_signature(numerator, denominator))
    return result if isinstance(result, dict) else f"Time signature set to {numerator}/{denominator}"


@mcp.tool()
async def get_transport_state() -> Any:
    """Get current transport state: playing, recording, tempo, position."""
    result = await _safe(_transport.get_transport_state())
    return result if isinstance(result, dict) else {}


# ──────────────────────── Tracks ────────────────────────


@mcp.tool()
async def list_tracks() -> Any:
    """List all tracks in the Live Set (id, name)."""
    result = await _safe(_tracks.list_tracks())
    return result if isinstance(result, list) else [result]


@mcp.tool()
async def create_midi_track(name: str = "") -> Any:
    """Create a new MIDI track. Optionally set a name."""
    result = await _safe(_tracks.create_midi_track(name=name if name else None))
    if isinstance(result, dict):
        return result
    return f"Created MIDI track at index {result}" + (f" named '{name}'" if name else "")


@mcp.tool()
async def create_audio_track(name: str = "") -> Any:
    """Create a new audio track. Optionally set a name."""
    result = await _safe(_tracks.create_audio_track(name=name if name else None))
    if isinstance(result, dict):
        return result
    return f"Created audio track at index {result}" + (f" named '{name}'" if name else "")


@mcp.tool()
async def create_return_track() -> Any:
    """Create a new return track (for sends/effects buses)."""
    result = await _safe(_tracks.create_return_track())
    if isinstance(result, dict):
        return result
    return f"Created return track at index {result}"


@mcp.tool()
async def delete_track(track_id: int) -> Any:
    """Delete a track by index."""
    result = await _safe(_tracks.delete_track(track_id))
    return result if isinstance(result, dict) else f"Deleted track {track_id}"


@mcp.tool()
async def rename_track(track_id: int, name: str) -> Any:
    """Rename a track."""
    result = await _safe(_tracks.rename_track(track_id, name))
    return result if isinstance(result, dict) else f"Renamed track {track_id} to '{name}'"


@mcp.tool()
async def set_track_volume(track_id: int, volume: float) -> Any:
    """Set track volume (0.0–1.0)."""
    result = await _safe(_tracks.set_track_volume(track_id, volume))
    return result if isinstance(result, dict) else f"Track {track_id} volume set to {volume}"


@mcp.tool()
async def set_track_pan(track_id: int, pan: float) -> Any:
    """Set track pan (-1.0 left to +1.0 right)."""
    result = await _safe(_tracks.set_track_pan(track_id, pan))
    return result if isinstance(result, dict) else f"Track {track_id} pan set to {pan}"


@mcp.tool()
async def mute_track(track_id: int, mute: bool = True) -> Any:
    """Mute or unmute a track."""
    result = await _safe(_tracks.mute_track(track_id, mute))
    return result if isinstance(result, dict) else f"Track {track_id} {'muted' if mute else 'unmuted'}"


@mcp.tool()
async def solo_track(track_id: int) -> Any:
    """Solo a track."""
    result = await _safe(_tracks.solo_track(track_id))
    return result if isinstance(result, dict) else f"Track {track_id} soloed"


@mcp.tool()
async def arm_track(track_id: int) -> Any:
    """Arm a track for recording."""
    result = await _safe(_tracks.arm_track(track_id))
    return result if isinstance(result, dict) else f"Track {track_id} armed"


@mcp.tool()
async def set_track_send(track_id: int, send_id: int, value: float) -> Any:
    """Set send level for a track (0.0–1.0)."""
    result = await _safe(_tracks.set_track_send(track_id, send_id, value))
    return result if isinstance(result, dict) else f"Track {track_id} send {send_id} set to {value}"


# ──────────────────────── Devices ────────────────────────


@mcp.tool()
async def list_devices(track_id: int) -> Any:
    """List all devices (plugins/effects) on a track."""
    result = await _safe(_devices.list_track_devices(track_id))
    return result if isinstance(result, list) else [result]


@mcp.tool()
async def get_device_parameters(track_id: int, device_id: int) -> Any:
    """Get parameters of a device (name, value, min, max)."""
    result = await _safe(_devices.get_device_parameters(track_id, device_id))
    return result if isinstance(result, list) else [result]


@mcp.tool()
async def set_device_parameter(track_id: int, device_id: int, param_id: int, value: float) -> Any:
    """Set a device parameter value in its native range (use get_device_parameters_full to see min/max)."""
    result = await _safe(_devices.set_device_parameter(track_id, device_id, param_id, value))
    return result if isinstance(result, dict) else f"Device {device_id} param {param_id} set to {value}"


@mcp.tool()
async def add_device(track_id: int, device_uri: str) -> Any:
    """Add an Ableton device to a track (e.g., 'Audio Effects/EQ Eight')."""
    result = await _safe(_devices.add_device(track_id, device_uri))
    return result if isinstance(result, dict) else f"Added '{device_uri}' to track {track_id}"


@mcp.tool()
async def remove_device(track_id: int, device_id: int) -> Any:
    """Remove a device from a track."""
    result = await _safe(_devices.remove_device(track_id, device_id))
    return result if isinstance(result, dict) else f"Removed device {device_id} from track {track_id}"


@mcp.tool()
async def enable_device(track_id: int, device_id: int) -> Any:
    """Enable a device on a track."""
    result = await _safe(_devices.enable_device(track_id, device_id))
    return result if isinstance(result, dict) else f"Enabled device {device_id} on track {track_id}"


@mcp.tool()
async def disable_device(track_id: int, device_id: int) -> Any:
    """Disable a device on a track."""
    result = await _safe(_devices.disable_device(track_id, device_id))
    return result if isinstance(result, dict) else f"Disabled device {device_id} on track {track_id}"


# ──────────────────────── Device Configure ────────────────────────


@mcp.tool()
async def get_device_parameters_full(track_id: int, device_id: int) -> Any:
    """Get full parameter dump of a device (JSON with name, value, min, max, default, value_string).

    Returns comprehensive info for ALL exposed parameters. Native devices expose
    all parameters; VST/AU only expose Configure mode parameters.
    """
    return await _safe(_devices.get_parameters_full(track_id, device_id))


@mcp.tool()
async def get_device_configure_list(track_id: int, device_id: int) -> Any:
    """Get Configure mode parameters for a device.

    Shows which parameters are currently accessible. For VST plugins,
    only parameters added to Configure mode in Ableton UI are listed.
    Includes is_plugin flag to identify VST/AU devices.
    """
    return await _safe(_devices.get_configure_list(track_id, device_id))


# ──────────────────────── Clips ────────────────────────


@mcp.tool()
async def list_clips(track_id: int) -> Any:
    """List clips on a track (Session View)."""
    result = await _safe(_clips.list_clips(track_id))
    return result if isinstance(result, list) else [result]


@mcp.tool()
async def create_midi_clip(track_id: int, scene_id: int, length_beats: float = 16.0) -> Any:
    """Create an empty MIDI clip (default 4 bars = 16 beats)."""
    return await _safe(_clips.create_midi_clip(track_id, scene_id, length_beats))


@mcp.tool()
async def add_notes_to_clip(track_id: int, scene_id: int, notes: list[MidiNote]) -> Any:
    """Add MIDI notes to a clip. Each note: {pitch: 0-127, time: beats, duration: beats, velocity: 0-127}."""
    result = await _safe(_clips.add_notes_to_clip(track_id, scene_id, notes))
    return result if isinstance(result, dict) else f"Added {result} notes to clip"


@mcp.tool()
async def get_clip_notes(track_id: int, scene_id: int) -> Any:
    """Get all MIDI notes from a clip."""
    result = await _safe(_clips.get_clip_notes(track_id, scene_id))
    return result if isinstance(result, list) else [result]


@mcp.tool()
async def remove_notes_from_clip(track_id: int, scene_id: int) -> Any:
    """Remove all notes from a clip."""
    result = await _safe(_clips.remove_notes_from_clip(track_id, scene_id))
    return result if isinstance(result, dict) else "Notes removed"


@mcp.tool()
async def set_clip_name(track_id: int, scene_id: int, name: str) -> Any:
    """Rename a clip."""
    result = await _safe(_clips.set_clip_name(track_id, scene_id, name))
    return result if isinstance(result, dict) else f"Clip renamed to '{name}'"


@mcp.tool()
async def duplicate_clip(track_id: int, scene_id: int) -> Any:
    """Duplicate a clip to the next slot."""
    result = await _safe(_clips.duplicate_clip(track_id, scene_id))
    return result if isinstance(result, dict) else f"Duplicated clip from scene {scene_id}"


@mcp.tool()
async def quantize_clip(track_id: int, scene_id: int, grid: float = 0.25) -> Any:
    """Quantize notes in a clip. Grid: 0.25=1/16, 0.5=1/8, 1.0=1/4."""
    result = await _safe(_clips.quantize_clip(track_id, scene_id, grid))
    return result if isinstance(result, dict) else f"Quantized clip (grid={grid})"


# ──────────────────────── Clip Automation ────────────────────────


@mcp.tool()
async def clip_automation_create(
    track_id: int,
    scene_id: int,
    param_type: int,
    p1: int = 0,
    p2: int = 0,
) -> Any:
    """Create/access automation envelope on a clip parameter.

    param_type: 0=volume, 1=pan, 2=send (p1=send_index), 3=device (p1=device_id, p2=param_id).
    """
    return await _safe(_clips.automation_create(track_id, scene_id, param_type, p1, p2))


@mcp.tool()
async def clip_automation_insert(
    track_id: int,
    scene_id: int,
    param_type: int,
    p1: int,
    p2: int,
    time: float,
    value: float,
) -> Any:
    """Insert an automation point into a clip envelope.

    param_type: 0=volume, 1=pan, 2=send (p1=send_index), 3=device (p1=device_id, p2=param_id).
    time: position in beats, value: parameter value in its native range.
    """
    return await _safe(
        _clips.automation_insert(track_id, scene_id, param_type, p1, p2, time, value),
    )


@mcp.tool()
async def clip_automation_get(
    track_id: int,
    scene_id: int,
    param_type: int,
    p1: int = 0,
    p2: int = 0,
) -> Any:
    """Get automation points from a clip envelope.

    Returns list of {time, value} dicts. param_type: 0=volume, 1=pan, 2=send, 3=device.
    """
    return await _safe(_clips.automation_get(track_id, scene_id, param_type, p1, p2))


@mcp.tool()
async def clip_automation_clear(
    track_id: int,
    scene_id: int,
    param_type: int,
    p1: int = 0,
    p2: int = 0,
) -> Any:
    """Clear automation envelope on a clip parameter.

    param_type: 0=volume, 1=pan, 2=send (p1=send_index), 3=device (p1=device_id, p2=param_id).
    """
    return await _safe(_clips.automation_clear(track_id, scene_id, param_type, p1, p2))


# ──────────────────────── Scenes ────────────────────────


@mcp.tool()
async def list_scenes() -> Any:
    """List all scenes in the Live Set."""
    result = await _safe(_mixer.list_scenes())
    return result if isinstance(result, list) else [result]


@mcp.tool()
async def fire_scene(scene_id: int) -> Any:
    """Launch (fire) a scene."""
    result = await _safe(_mixer.fire_scene(scene_id))
    return result if isinstance(result, dict) else f"Fired scene {scene_id}"


@mcp.tool()
async def create_scene(index: int = -1) -> Any:
    """Create a new scene (-1 = append at end)."""
    result = await _safe(_mixer.create_scene(index))
    return result if isinstance(result, dict) else f"Created scene at index {index}"


# ──────────────────────── Mixer ────────────────────────


@mcp.tool()
async def get_master_volume() -> Any:
    """Get master track volume (0.0–1.0)."""
    return await _safe(_mixer.get_master_volume())


@mcp.tool()
async def set_master_volume(value: float) -> Any:
    """Set master track volume (0.0–1.0)."""
    result = await _safe(_mixer.set_master_volume(value))
    return result if isinstance(result, dict) else f"Master volume set to {value}"


@mcp.tool()
async def get_mixer_state() -> Any:
    """Get full mixer state: master volume and all tracks (volume, pan, mute, solo)."""
    return await _safe(_mixer.get_mixer_state())


@mcp.tool()
async def get_project_info() -> Any:
    """Get project info: tempo, time signature, number of tracks/scenes, track names."""
    return await _safe(_mixer.get_project_info())


# ──────────────────────── Browser ────────────────────────


@mcp.tool()
async def browser_list_plugins() -> Any:
    """List all plugins (VST, AU, native) from Ableton's browser. Returns [{name, uri, type}]."""
    return await _safe(_browser.list_plugins())


@mcp.tool()
async def browser_list_instruments() -> Any:
    """List all instruments from Ableton's browser. Returns [{name, uri, type}]."""
    return await _safe(_browser.list_instruments())


@mcp.tool()
async def browser_list_audio_effects() -> Any:
    """List all audio effects from Ableton's browser. Returns [{name, uri, type}]."""
    return await _safe(_browser.list_audio_effects())


@mcp.tool()
async def browser_list_midi_effects() -> Any:
    """List all MIDI effects from Ableton's browser. Returns [{name, uri, type}]."""
    return await _safe(_browser.list_midi_effects())


@mcp.tool()
async def browser_search(query: str) -> Any:
    """Search Ableton's browser for plugins/instruments/effects by name."""
    return await _safe(_browser.search(query))


@mcp.tool()
async def browser_load_plugin(track_id: int, name_or_uri: str) -> Any:
    """Load a plugin/instrument/effect on a track by name or browser URI.

    Searches instruments, plugins, audio effects, MIDI effects.
    Example: browser_load_plugin(0, "Wavetable") or browser_load_plugin(1, "Serum").
    """
    return await _safe(_browser.load_plugin(track_id, name_or_uri))


@mcp.tool()
async def browser_plugins_count() -> Any:
    """Get the number of available plugins without fetching the full list."""
    return await _safe(_browser.get_plugins_count())


# ──────────────────────── MIDI Generator ────────────────────────


@mcp.tool()
async def generate_drums(
    style: str = "rnb", bars: int = 4, tempo: int = 128, humanize: bool = True,
) -> Any:
    """Generate a drum pattern. Styles: 'rnb', 'trap', 'pop'."""
    return generate_drum_pattern(style=style, bars=bars, tempo=tempo, humanize=humanize)


@mcp.tool()
async def generate_bass(
    key: str = "C", scale: str = "minor", bars: int = 4,
    chord_progression: list[str] | None = None, octave: int = 2, style: str = "rnb",
) -> Any:
    """Generate a bass line following a chord progression."""
    return generate_bass_line(
        key=key, scale=scale, chord_progression=chord_progression,
        bars=bars, octave=octave, style=style,
    )


@mcp.tool()
async def generate_chords(
    chords: list[str], bars: int = 4, octave: int = 4,
    style: str = "spread", rhythm: str = "whole",
) -> Any:
    """Generate a chord progression. Rhythm: 'whole' or 'half'."""
    return generate_chord_progression(
        chords=chords, bars=bars, octave=octave, style=style, rhythm=rhythm,
    )


@mcp.tool()
async def generate_chord(chord: str = "Cm7", octave: int = 4, style: str = "spread") -> Any:
    """Generate a single chord voicing (notes at time=0)."""
    return generate_chord_voicing(chord=chord, octave=octave, style=style)


@mcp.tool()
async def generate_melody_line(
    key: str = "C", scale: str = "minor", bars: int = 4,
    style: str = "rnb", octave: int = 5,
    contour: str = "arch",
) -> Any:
    """Generate a melody line.

    Args:
        key: Root note (e.g., 'C', 'F#').
        scale: Scale type (e.g., 'minor', 'major', 'dorian').
        bars: Number of bars to generate.
        style: 'rnb' (syncopated) or 'simple' (straight 8ths).
        octave: Base octave for the melody.
        contour: Melodic shape — 'arch', 'descending', 'ascending', 'wave', 'flat'.
    """
    return generate_melody(key=key, scale=scale, bars=bars, style=style, octave=octave, contour=contour)


@mcp.tool()
async def list_progressions() -> Any:
    """List all available chord progressions (pop_4chord, blues_12bar, trap_dark, etc.)."""
    return _list_progressions()


@mcp.tool()
async def get_progression_chords(
    key: str = "C", progression: str = "pop_4chord", octave: int = 4,
) -> Any:
    """Get chord names for a progression in a given key.

    Args:
        key: Root note (C, D, E, F, G, A, B).
        progression: Name from list_progressions (e.g., 'pop_4chord', 'blues_12bar', 'trap_dark').
        octave: Base octave for the chords.
    """
    return _get_progression_chords(key=key, progression=progression, octave=octave)


# ──────────────────────── Main ────────────────────────


if __name__ == "__main__":
    logger.info("Starting Ableton Control MCP Server...")
    logger.info("Tools registered: %d", len(mcp._tool_manager._tools))
    mcp.run(transport="stdio")
