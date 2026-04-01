"""AI Producer — Create Full Track orchestrator.

Generates a complete arrangement in Ableton using:
- Genre templates (BPM, key, track layout)
- Sound Catalog (preset search across 66K+ presets)
- MIDI generators (drums, bass, chords, melody)
- ALS Editor (arrangement clips, automation, markers)
- KB Recommender (effect chains per track)
- Browser API (plugin loading)

Usage:
    plan = create_track_plan("dark_rnb", bpm=95, key="Cm")
    result = build_track(plan, als_path="path/to/project.als")
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any

from src.shared.logger import get_logger

logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

BEATS_PER_BAR = 4  # 4/4 time


@dataclass
class TrackPlan:
    """Plan for a single track in the arrangement."""

    name: str
    track_type: str  # drums, bass, synth, vocal, fx
    instrument: str = ""  # Plugin name to load
    preset_id: str = ""  # Preset ID from Sound Catalog
    preset_name: str = ""
    midi_style: str = ""  # MIDI generator style parameter
    bars: int = 8
    sections: list[dict[str, Any]] = field(default_factory=list)
    effects: list[dict[str, Any]] = field(default_factory=list)
    automation: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class ArrangementPlan:
    """Full track plan ready for execution."""

    genre: str
    bpm: int
    key: str
    scale: str = "minor"
    time_signature: str = "4/4"
    tracks: list[TrackPlan] = field(default_factory=list)
    sections: list[dict[str, Any]] = field(default_factory=list)
    markers: list[dict[str, Any]] = field(default_factory=list)
    total_bars: int = 64
    chord_progression: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Default progressions per genre
# ---------------------------------------------------------------------------

GENRE_PROGRESSIONS: dict[str, str] = {
    "dark_rnb": "trap_dark",
    "rnb_modern": "trap_dark",
    "trap": "trap_dark",
    "pop": "pop_4chord",
    "lofi_hiphop": "lofi_jazz",
    "neo_soul": "neo_soul_dorian",
    "drill": "phrygian_dark",
    "house": "pop_4chord",
    "afrobeats": "pop_4chord",
    "reggaeton": "reggaeton_dembow",
}

# Default section structure (bars)
DEFAULT_SECTIONS = [
    {"name": "Intro", "bars": 8, "energy": 0.3},
    {"name": "Verse 1", "bars": 16, "energy": 0.5},
    {"name": "Chorus 1", "bars": 8, "energy": 0.8},
    {"name": "Verse 2", "bars": 16, "energy": 0.6},
    {"name": "Chorus 2", "bars": 8, "energy": 0.9},
    {"name": "Outro", "bars": 8, "energy": 0.2},
]


# ---------------------------------------------------------------------------
# Planning phase
# ---------------------------------------------------------------------------


def create_track_plan(
    genre: str = "dark_rnb",
    bpm: int | None = None,
    key: str | None = None,
    scale: str = "minor",
    sections: list[dict[str, Any]] | None = None,
) -> ArrangementPlan:
    """Create a full arrangement plan from genre template + Sound Catalog.

    This is the planning phase — no Ableton interaction yet.

    Args:
        genre: Genre name (dark_rnb, trap, pop, etc.).
        bpm: Override BPM (or random from genre range).
        key: Override key (or random from genre suggestions).
        scale: Scale type.
        sections: Custom section structure (or use default).

    Returns:
        ArrangementPlan ready for build_track().
    """
    from src.plugin_intelligence.templates import GENRE_TEMPLATES

    template = GENRE_TEMPLATES.get(genre.lower())
    if not template:
        template = GENRE_TEMPLATES.get("rnb_modern", {})
        logger.warning("Genre '%s' not found, falling back to rnb_modern", genre)

    # BPM
    bpm_range = template.get("bpm_range", [90, 120])
    if bpm is None:
        bpm = random.randint(bpm_range[0], bpm_range[1])
    bpm = max(bpm_range[0], min(bpm_range[1], bpm))

    # Key
    key_suggestions = template.get("key_suggestions", ["Cm"])
    if key is None:
        key = random.choice(key_suggestions)

    # Sections
    plan_sections = sections or DEFAULT_SECTIONS

    # Total bars
    total_bars = 0
    for s in plan_sections:
        bars_val: int = s["bars"]  # type: ignore[assignment]
        total_bars += bars_val

    # Chord progression
    progression_name = GENRE_PROGRESSIONS.get(genre.lower(), "pop_4chord")
    chords = _get_chords(key, progression_name)

    # Build track plans from template
    track_plans = _plan_tracks(
        template_tracks=template.get("tracks", []),
        genre=genre,
        key=key,
        scale=scale,
        bpm=bpm,
        chords=chords,
        plan_sections=plan_sections,
    )

    # Markers from sections
    markers = _sections_to_markers(plan_sections)

    plan = ArrangementPlan(
        genre=genre,
        bpm=bpm,
        key=key,
        scale=scale,
        time_signature=template.get("time_signature", "4/4"),
        tracks=track_plans,
        sections=plan_sections,
        markers=markers,
        total_bars=total_bars,
        chord_progression=chords,
    )

    logger.info(
        "Created plan: %s, %d BPM, key=%s, %d tracks, %d bars",
        genre, bpm, key, len(plan.tracks), total_bars,
    )
    return plan


def _get_chords(key: str, progression_name: str) -> list[str]:
    """Get chord names from progression."""
    try:
        from src.ableton_control.midi_generator import get_progression_chords

        return get_progression_chords(key, progression_name)
    except Exception:
        # Fallback basic progression
        return [f"{key}m", f"{key}m", f"{key}m", f"{key}m"]


def _plan_tracks(
    template_tracks: list[dict[str, Any]],
    genre: str,
    key: str,
    scale: str,
    bpm: int,
    chords: list[str],
    plan_sections: list[dict[str, Any]],
) -> list[TrackPlan]:
    """Create TrackPlan for each template track."""
    plans: list[TrackPlan] = []

    for tmpl in template_tracks:
        track_type = tmpl.get("type", "synth")
        track_name = tmpl.get("name", "Track")
        instruments = tmpl.get("instruments", [])

        # Skip vocal tracks (no auto-generation)
        if track_type == "vocal":
            continue

        # Pick instrument
        instrument = _select_instrument(instruments, track_type, genre)

        # Determine MIDI style
        midi_style = _get_midi_style(track_type, genre)

        # Plan sections for this track
        track_sections = _plan_track_sections(
            track_name, track_type, plan_sections, key, scale, chords, midi_style, bpm,
        )

        # Plan effects
        effects = _plan_effects(track_type, genre)

        # Plan automation
        automation = _plan_automation(track_type, plan_sections)

        plans.append(TrackPlan(
            name=track_name,
            track_type=track_type,
            instrument=instrument,
            midi_style=midi_style,
            bars=sum(s["bars"] for s in plan_sections),
            sections=track_sections,
            effects=effects,
            automation=automation,
        ))

    return plans


def _select_instrument(
    instruments: list[str],
    track_type: str,
    genre: str,
) -> str:
    """Select best instrument from template list, optionally using Sound Catalog."""
    if not instruments:
        return ""

    # Try Sound Catalog for smarter selection
    try:
        from src.sound_catalog.search import search_for_genre

        results = search_for_genre(genre, role=track_type, n_results=3)
        if results:
            # Pick from catalog if it matches one of template instruments
            for r in results:
                plugin = str(r.get("plugin", ""))
                if plugin in instruments:
                    return plugin
    except Exception:
        pass

    # Fallback: first available from template
    return instruments[0]


def _get_midi_style(track_type: str, genre: str) -> str:
    """Map track type + genre to MIDI generator style."""
    genre_lower = genre.lower()

    style_map: dict[str, dict[str, str]] = {
        "drums": {
            "dark_rnb": "rnb", "rnb_modern": "rnb", "trap": "trap",
            "pop": "pop", "drill": "drill", "house": "house",
            "afrobeats": "afrobeats", "lofi_hiphop": "lofi",
            "neo_soul": "rnb", "reggaeton": "reggaeton",
        },
        "bass": {
            "dark_rnb": "rnb", "rnb_modern": "rnb", "trap": "simple",
            "pop": "simple", "drill": "simple", "house": "simple",
        },
    }

    if track_type in style_map:
        return style_map[track_type].get(genre_lower, "rnb")
    return "rnb"


def _plan_track_sections(
    track_name: str,
    track_type: str,
    sections: list[dict[str, Any]],
    key: str,
    scale: str,
    chords: list[str],
    midi_style: str,
    bpm: int,
) -> list[dict[str, Any]]:
    """Plan MIDI content for each section of a track."""
    result: list[dict[str, Any]] = []
    position = 0.0  # in beats

    for section in sections:
        bars = section["bars"]
        energy = section.get("energy", 0.5)
        section_length = bars * BEATS_PER_BAR

        # Some tracks are silent in some sections
        active = _is_track_active(track_type, section["name"], energy)

        if active:
            result.append({
                "name": f"{track_name} - {section['name']}",
                "position": position,
                "length": section_length,
                "track_type": track_type,
                "key": key,
                "scale": scale,
                "chords": chords,
                "style": midi_style,
                "bars": bars,
                "bpm": bpm,
                "energy": energy,
            })

        position += section_length

    return result


def _is_track_active(track_type: str, section_name: str, energy: float) -> bool:
    """Decide if a track plays in a given section based on energy."""
    section_lower = section_name.lower()

    # Drums always play except intro (sometimes)
    if track_type == "drums":
        if "intro" in section_lower and energy < 0.3:
            return False
        return True

    # Bass plays from verse onwards
    if track_type == "bass":
        return energy >= 0.4

    # Synth/pad: depends on energy
    if "intro" in section_lower:
        return energy >= 0.2  # pad in intro is ok
    if "outro" in section_lower:
        return energy >= 0.15

    return True  # play in verse/chorus


def _plan_effects(track_type: str, genre: str) -> list[dict[str, Any]]:
    """Plan effect chain for a track using KB recommender."""
    try:
        from src.plugin_intelligence.recommender import PluginRecommender

        rec = PluginRecommender()
        chain = rec.suggest_chain(
            task=f"process {track_type}",
            genre=genre,
        )
        return chain[:4]  # Top 4 effects
    except Exception as e:
        logger.debug("Could not get effect chain: %s", e)
        return []


def _plan_automation(
    track_type: str,
    sections: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Plan automation curves for a track."""
    automations: list[dict[str, Any]] = []
    position = 0.0

    # Volume automation: fade in intro, full in chorus, fade out outro
    volume_points: list[list[float]] = []
    for section in sections:
        bars = section["bars"]
        energy = section.get("energy", 0.5)
        section_end = position + bars * BEATS_PER_BAR

        # Volume follows energy
        vol = 0.6 + energy * 0.35  # 0.6–0.95 range

        if "intro" in section["name"].lower():
            # Fade in
            volume_points.append([position, 0.0])
            volume_points.append([section_end, vol])
        elif "outro" in section["name"].lower():
            # Fade out
            volume_points.append([position, vol])
            volume_points.append([section_end, 0.0])
        else:
            volume_points.append([position, vol])

        position = section_end

    if volume_points:
        automations.append({
            "param_name": "Volume",
            "points": volume_points,
        })

    return automations


def _sections_to_markers(sections: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Convert sections to Ableton markers."""
    markers: list[dict[str, Any]] = []
    position = 0.0
    for section in sections:
        markers.append({"name": section["name"], "time": position})
        position += section["bars"] * BEATS_PER_BAR
    return markers


# ---------------------------------------------------------------------------
# Build phase — execute plan against ALS file
# ---------------------------------------------------------------------------


def _set_tempo_xml(tree: Any, bpm: int) -> None:
    """Set tempo in .als XML (MasterTrack/DeviceChain/Mixer/Tempo/Manual@Value)."""
    root = tree.getroot()
    liveset = root if root.tag == "LiveSet" else root.find(".//LiveSet")
    if liveset is None:
        return
    for xpath in [
        "MasterTrack/DeviceChain/Mixer/Tempo/Manual",
        "Transport/Tempo/Manual",
    ]:
        el = liveset.find(xpath)
        if el is not None:
            el.set("Value", str(float(bpm)))
            return


def build_track(
    plan: ArrangementPlan,
    als_path: str,
) -> dict[str, Any]:
    """Execute arrangement plan: create clips, automation, markers in .als file.

    Args:
        plan: ArrangementPlan from create_track_plan().
        als_path: Path to Ableton .als project file.

    Returns:
        Summary dict with track count, clip count, etc.
    """
    from src.als_editor.automation import als_add_automation
    from src.als_editor.midi_clip import als_add_midi_clip
    from src.als_editor.parser import als_read, als_write
    from src.als_editor.song_structure import als_set_markers

    logger.info("Building track: %s, %d BPM, key=%s", plan.genre, plan.bpm, plan.key)

    # Load project
    tree = als_read(als_path)

    # Set tempo in XML
    _set_tempo_xml(tree, plan.bpm)

    # Track stats
    clips_added = 0
    automations_added = 0

    for track_idx, track_plan in enumerate(plan.tracks):
        logger.info("Building track %d: %s (%s)", track_idx, track_plan.name, track_plan.track_type)

        # Generate MIDI for each section
        for section in track_plan.sections:
            notes = _generate_midi_for_section(section)
            if not notes:
                continue

            als_add_midi_clip(
                tree,
                track_index=track_idx,
                position=section["position"],
                length=section["length"],
                notes=notes,
                name=section.get("name", ""),
            )
            clips_added += 1

        # Add automation
        for auto in track_plan.automation:
            try:
                als_add_automation(
                    tree,
                    track_index=track_idx,
                    param_name=auto["param_name"],
                    points=[tuple(p) for p in auto["points"]],
                )
                automations_added += 1
            except Exception as e:
                logger.warning("Automation failed for %s: %s", track_plan.name, e)

    # Set markers
    als_set_markers(tree, plan.markers)

    # Save
    als_write(tree, als_path)

    result = {
        "status": "ok",
        "genre": plan.genre,
        "bpm": plan.bpm,
        "key": plan.key,
        "tracks": len(plan.tracks),
        "clips_added": clips_added,
        "automations_added": automations_added,
        "markers": len(plan.markers),
        "total_bars": plan.total_bars,
        "sections": [s["name"] for s in plan.sections],
    }

    logger.info("Track built: %d clips, %d automations, %d markers", clips_added, automations_added, len(plan.markers))
    return result


def _generate_midi_for_section(section: dict[str, Any]) -> list[Any]:
    """Generate MIDI notes for a section using appropriate generator."""
    track_type = section.get("track_type", "")
    key = section.get("key", "C")
    scale = section.get("scale", "minor")
    chords = section.get("chords", [])
    style = section.get("style", "rnb")
    bars = section.get("bars", 8)
    bpm = section.get("bpm", 120)

    try:
        if track_type == "drums":
            from src.ableton_control.midi_generator import generate_drum_pattern
            return list(generate_drum_pattern(style=style, bars=bars, tempo=bpm))

        if track_type == "bass":
            from src.ableton_control.midi_generator import generate_bass_line
            return list(generate_bass_line(
                key=key, scale=scale, bars=bars,
                chord_progression=chords if chords else None,
                style=style,
            ))

        if track_type == "synth":
            # Decide: chords or melody based on track name
            name = section.get("name", "").lower()
            if any(w in name for w in ["pad", "chord", "keys"]):
                from src.ableton_control.midi_generator import generate_chord_progression
                if chords:
                    return list(generate_chord_progression(
                        chords=chords, bars=bars,
                        style="spread", rhythm="whole",
                    ))
            else:
                from src.ableton_control.midi_generator import generate_melody
                return list(generate_melody(
                    key=key, scale=scale, bars=bars,
                    style=style if style in ("rnb", "simple") else "rnb",
                    contour="arch",
                ))

        if track_type == "guitar":
            from src.ableton_control.midi_generator import generate_chord_progression
            if chords:
                return list(generate_chord_progression(
                    chords=chords, bars=bars,
                    style="close", rhythm="half",
                ))

    except Exception as e:
        logger.warning("MIDI generation failed for %s: %s", track_type, e)

    return []


# ---------------------------------------------------------------------------
# High-level: plan + build in one call
# ---------------------------------------------------------------------------


def create_full_track(
    genre: str = "dark_rnb",
    bpm: int | None = None,
    key: str | None = None,
    scale: str = "minor",
    als_path: str = "",
    sections: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Create a full track: plan → build → save.

    Args:
        genre: Genre name.
        bpm: BPM override.
        key: Key override.
        scale: Scale type.
        als_path: Path to .als file. Required.
        sections: Custom section structure.

    Returns:
        Build result dict.
    """
    if not als_path:
        return {"error": "als_path is required"}

    plan = create_track_plan(genre, bpm, key, scale, sections)
    return build_track(plan, als_path)
