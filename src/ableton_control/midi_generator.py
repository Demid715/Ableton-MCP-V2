"""MIDI pattern generation for drums, bass, chords, melodies.

All generators return lists of MidiNote dicts compatible with ClipManager.add_notes_to_clip().
Style focus: R&B / Pop / The Weeknd.
"""

import math
import random
from typing import Any, Literal

from src.ableton_control.clip_manager import MidiNote

# --- Music theory constants ---

# Note name → semitone offset from C
NOTE_MAP: dict[str, int] = {
    "C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3,
    "E": 4, "F": 5, "F#": 6, "Gb": 6, "G": 7, "G#": 8,
    "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11,
}

# Scale intervals (semitones from root)
SCALE_INTERVALS: dict[str, list[int]] = {
    "major": [0, 2, 4, 5, 7, 9, 11],
    "minor": [0, 2, 3, 5, 7, 8, 10],
    "dorian": [0, 2, 3, 5, 7, 9, 10],
    "phrygian": [0, 1, 3, 5, 7, 8, 10],
    "lydian": [0, 2, 4, 6, 7, 9, 11],
    "mixolydian": [0, 2, 4, 5, 7, 9, 10],
    "locrian": [0, 1, 3, 5, 6, 8, 10],
    "harmonic_minor": [0, 2, 3, 5, 7, 8, 11],
    "melodic_minor": [0, 2, 3, 5, 7, 9, 11],
    "phrygian_dominant": [0, 1, 4, 5, 7, 8, 10],
    "lydian_dominant": [0, 2, 4, 6, 7, 9, 10],
    "whole_tone": [0, 2, 4, 6, 8, 10],
    "altered": [0, 1, 3, 4, 6, 8, 10],
    "blues": [0, 3, 5, 6, 7, 10],
    "pentatonic_minor": [0, 3, 5, 7, 10],
    "pentatonic_major": [0, 2, 4, 7, 9],
    "hirajoshi": [0, 2, 3, 7, 8],
    "hungarian_minor": [0, 2, 3, 6, 7, 8, 11],
}

# GM drum map (MIDI channel 10 convention)
DRUM_KICK = 36
DRUM_SNARE = 38
DRUM_CLAP = 39
DRUM_CLOSED_HH = 42
DRUM_OPEN_HH = 46
DRUM_RIMSHOT = 37
DRUM_PERC = 56  # cowbell / perc

# Chord quality → intervals from root
CHORD_INTERVALS: dict[str, list[int]] = {
    "maj": [0, 4, 7],
    "min": [0, 3, 7],
    "dim": [0, 3, 6],
    "aug": [0, 4, 8],
    "sus2": [0, 2, 7],
    "sus4": [0, 5, 7],
    "maj7": [0, 4, 7, 11],
    "min7": [0, 3, 7, 10],
    "dom7": [0, 4, 7, 10],
    "dim7": [0, 3, 6, 9],
    "m7b5": [0, 3, 6, 10],
    "mMaj7": [0, 3, 7, 11],
    "aug7": [0, 4, 8, 10],
    "7sus4": [0, 5, 7, 10],
    "6": [0, 4, 7, 9],
    "m6": [0, 3, 7, 9],
    "add9": [0, 4, 7, 14],
    "add11": [0, 4, 7, 17],
    "min9": [0, 3, 7, 10, 14],
    "maj9": [0, 4, 7, 11, 14],
    "dom9": [0, 4, 7, 10, 14],
    "min11": [0, 3, 7, 10, 14, 17],
    "dom11": [0, 4, 7, 10, 14, 17],
    "min13": [0, 3, 7, 10, 14, 17, 21],
    "dom13": [0, 4, 7, 10, 14, 17, 21],
    "69": [0, 4, 7, 9, 14],
    "7b5": [0, 4, 6, 10],
    "7#5": [0, 4, 8, 10],
    "7b9": [0, 4, 7, 10, 13],
    "7#9": [0, 4, 7, 10, 15],
    "7#11": [0, 4, 7, 10, 14, 18],
}

DrumStyle = Literal["rnb", "trap", "pop", "drill", "house", "afrobeats", "lofi", "reggaeton"]


def _note_to_midi(note: str, octave: int = 4) -> int:
    """Convert note name + octave to MIDI pitch. E.g., 'C', 4 → 60."""
    semitone = NOTE_MAP.get(note, 0)
    return max(0, min(127, (octave + 1) * 12 + semitone))


def _build_scale(key: str, scale: str, octave: int = 4) -> list[int]:
    """Build list of MIDI pitches for a scale across 2 octaves."""
    root = _note_to_midi(key, octave)
    intervals = SCALE_INTERVALS.get(scale, SCALE_INTERVALS["minor"])
    pitches: list[int] = []
    for oct_offset in range(2):
        for interval in intervals:
            p = root + interval + oct_offset * 12
            if 0 <= p <= 127:
                pitches.append(p)
    return pitches


def _parse_chord(chord_str: str) -> tuple[str, str]:
    """Parse chord string like 'Cm7' → ('C', 'min7'), 'F#maj7' → ('F#', 'maj7').

    Supports: Cm, Cmaj, Cm7, Cmaj7, C7, Cdim, Caug, Csus2, Csus4, Cadd9, Cm9, Cmaj9.
    Default quality: 'maj'.
    """
    # Extract root note (1-2 chars)
    if len(chord_str) >= 2 and chord_str[1] in ("#", "b"):
        root = chord_str[:2]
        quality_str = chord_str[2:]
    else:
        root = chord_str[:1]
        quality_str = chord_str[1:]

    # Map shorthand to chord quality keys
    quality_map: dict[str, str] = {
        "": "maj", "m": "min", "maj": "maj", "min": "min",
        "m7": "min7", "maj7": "maj7", "min7": "min7", "7": "dom7",
        "dim": "dim", "dim7": "dim7", "aug": "aug", "aug7": "aug7",
        "sus2": "sus2", "sus4": "sus4", "7sus4": "7sus4",
        "m7b5": "m7b5", "mMaj7": "mMaj7",
        "6": "6", "m6": "m6", "69": "69",
        "add9": "add9", "add11": "add11",
        "m9": "min9", "min9": "min9", "maj9": "maj9", "9": "dom9",
        "m11": "min11", "min11": "min11", "11": "dom11",
        "m13": "min13", "min13": "min13", "13": "dom13",
        "7b5": "7b5", "7#5": "7#5", "7b9": "7b9", "7#9": "7#9", "7#11": "7#11",
    }
    quality = quality_map.get(quality_str, "maj")
    return root, quality


# --- Drum patterns ---

# Each pattern: list of (step_in_16ths, pitch, velocity_base)
_RNB_DRUM_BASE: list[tuple[int, int, int]] = [
    # Kick: 1 and 3 (with ghost on 2.3)
    (0, DRUM_KICK, 110), (6, DRUM_KICK, 75), (8, DRUM_KICK, 105),
    # Snare/clap on 2 and 4
    (4, DRUM_CLAP, 100), (12, DRUM_SNARE, 105),
    # Hi-hats: every 8th with accents
    (0, DRUM_CLOSED_HH, 70), (2, DRUM_CLOSED_HH, 55),
    (4, DRUM_CLOSED_HH, 80), (6, DRUM_CLOSED_HH, 55),
    (8, DRUM_CLOSED_HH, 70), (10, DRUM_CLOSED_HH, 55),
    (12, DRUM_CLOSED_HH, 80), (14, DRUM_CLOSED_HH, 55),
]

_TRAP_DRUM_BASE: list[tuple[int, int, int]] = [
    # Kick: syncopated
    (0, DRUM_KICK, 115), (3, DRUM_KICK, 85), (7, DRUM_KICK, 90),
    (10, DRUM_KICK, 100),
    # Snare on 2 and 4
    (4, DRUM_SNARE, 105), (12, DRUM_SNARE, 110),
    # Rapid hi-hats (16th notes)
    (0, DRUM_CLOSED_HH, 80), (1, DRUM_CLOSED_HH, 55),
    (2, DRUM_CLOSED_HH, 70), (3, DRUM_CLOSED_HH, 55),
    (4, DRUM_CLOSED_HH, 80), (5, DRUM_CLOSED_HH, 55),
    (6, DRUM_CLOSED_HH, 70), (7, DRUM_CLOSED_HH, 55),
    (8, DRUM_CLOSED_HH, 80), (9, DRUM_CLOSED_HH, 55),
    (10, DRUM_CLOSED_HH, 70), (11, DRUM_CLOSED_HH, 55),
    (12, DRUM_CLOSED_HH, 80), (13, DRUM_CLOSED_HH, 55),
    (14, DRUM_CLOSED_HH, 70), (15, DRUM_OPEN_HH, 75),
]

_POP_DRUM_BASE: list[tuple[int, int, int]] = [
    # Four-on-the-floor kick
    (0, DRUM_KICK, 110), (4, DRUM_KICK, 105),
    (8, DRUM_KICK, 110), (12, DRUM_KICK, 105),
    # Snare on 2 and 4
    (4, DRUM_SNARE, 100), (12, DRUM_SNARE, 100),
    # Hi-hats on 8ths
    (0, DRUM_CLOSED_HH, 75), (2, DRUM_CLOSED_HH, 60),
    (4, DRUM_CLOSED_HH, 75), (6, DRUM_CLOSED_HH, 60),
    (8, DRUM_CLOSED_HH, 75), (10, DRUM_CLOSED_HH, 60),
    (12, DRUM_CLOSED_HH, 75), (14, DRUM_OPEN_HH, 70),
]

_DRILL_DRUM_BASE: list[tuple[int, int, int]] = [
    # Kick: sparse, syncopated (UK drill style)
    (0, DRUM_KICK, 115), (5, DRUM_KICK, 90), (10, DRUM_KICK, 100),
    # Snare on 2 and 4
    (4, DRUM_SNARE, 110), (12, DRUM_SNARE, 110),
    # Hi-hats: triplet-based rapid rolls with ghost notes
    (0, DRUM_CLOSED_HH, 85), (1, DRUM_CLOSED_HH, 50),
    (2, DRUM_CLOSED_HH, 75), (3, DRUM_CLOSED_HH, 50),
    (4, DRUM_CLOSED_HH, 85), (5, DRUM_CLOSED_HH, 45),
    (6, DRUM_CLOSED_HH, 70), (7, DRUM_CLOSED_HH, 50),
    (8, DRUM_CLOSED_HH, 85), (9, DRUM_CLOSED_HH, 50),
    (10, DRUM_CLOSED_HH, 70), (11, DRUM_CLOSED_HH, 45),
    (12, DRUM_CLOSED_HH, 85), (13, DRUM_CLOSED_HH, 50),
    (14, DRUM_CLOSED_HH, 70), (15, DRUM_OPEN_HH, 80),
    # Rimshot accents
    (6, DRUM_RIMSHOT, 65), (14, DRUM_RIMSHOT, 60),
]

_HOUSE_DRUM_BASE: list[tuple[int, int, int]] = [
    # Four-on-the-floor kick
    (0, DRUM_KICK, 115), (4, DRUM_KICK, 110),
    (8, DRUM_KICK, 115), (12, DRUM_KICK, 110),
    # Clap on 2 and 4
    (4, DRUM_CLAP, 100), (12, DRUM_CLAP, 100),
    # Off-beat open hats (classic house)
    (2, DRUM_OPEN_HH, 80), (6, DRUM_OPEN_HH, 75),
    (10, DRUM_OPEN_HH, 80), (14, DRUM_OPEN_HH, 75),
    # Closed hats on 16ths (softer)
    (0, DRUM_CLOSED_HH, 55), (1, DRUM_CLOSED_HH, 40),
    (3, DRUM_CLOSED_HH, 40), (4, DRUM_CLOSED_HH, 55),
    (5, DRUM_CLOSED_HH, 40), (7, DRUM_CLOSED_HH, 40),
    (8, DRUM_CLOSED_HH, 55), (9, DRUM_CLOSED_HH, 40),
    (11, DRUM_CLOSED_HH, 40), (12, DRUM_CLOSED_HH, 55),
    (13, DRUM_CLOSED_HH, 40), (15, DRUM_CLOSED_HH, 40),
    # Percussion accent
    (8, DRUM_PERC, 60),
]

_AFROBEATS_DRUM_BASE: list[tuple[int, int, int]] = [
    # Kick: bouncy pattern
    (0, DRUM_KICK, 110), (5, DRUM_KICK, 85), (8, DRUM_KICK, 100),
    (13, DRUM_KICK, 80),
    # Snare on 2 and 4
    (4, DRUM_SNARE, 95), (12, DRUM_SNARE, 100),
    # Hi-hats: swung 8ths
    (0, DRUM_CLOSED_HH, 80), (2, DRUM_CLOSED_HH, 60),
    (4, DRUM_CLOSED_HH, 75), (6, DRUM_CLOSED_HH, 55),
    (8, DRUM_CLOSED_HH, 80), (10, DRUM_CLOSED_HH, 60),
    (12, DRUM_CLOSED_HH, 75), (14, DRUM_CLOSED_HH, 55),
    # Percussion: shaker / conga pattern (cross-rhythm 3:2)
    (0, DRUM_PERC, 70), (3, DRUM_PERC, 60), (6, DRUM_PERC, 65),
    (8, DRUM_PERC, 70), (11, DRUM_PERC, 60), (14, DRUM_PERC, 65),
    # Open hat accents
    (6, DRUM_OPEN_HH, 65), (14, DRUM_OPEN_HH, 65),
]

_LOFI_DRUM_BASE: list[tuple[int, int, int]] = [
    # Kick: laid-back boom bap
    (0, DRUM_KICK, 95), (7, DRUM_KICK, 80), (10, DRUM_KICK, 90),
    # Snare on 2 and 4 (softer, lo-fi feel)
    (4, DRUM_SNARE, 85), (12, DRUM_SNARE, 90),
    # Hi-hats: relaxed 8ths with swing
    (0, DRUM_CLOSED_HH, 65), (2, DRUM_CLOSED_HH, 45),
    (4, DRUM_CLOSED_HH, 60), (6, DRUM_CLOSED_HH, 40),
    (8, DRUM_CLOSED_HH, 65), (10, DRUM_CLOSED_HH, 45),
    (12, DRUM_CLOSED_HH, 60), (14, DRUM_OPEN_HH, 55),
    # Rimshot ghost
    (6, DRUM_RIMSHOT, 40), (14, DRUM_RIMSHOT, 35),
]

_REGGAETON_DRUM_BASE: list[tuple[int, int, int]] = [
    # Kick: dembow pattern
    (0, DRUM_KICK, 110), (3, DRUM_KICK, 90),
    (8, DRUM_KICK, 105), (11, DRUM_KICK, 85),
    # Snare/clap: dembow offbeats
    (4, DRUM_SNARE, 100), (7, DRUM_CLAP, 80),
    (12, DRUM_SNARE, 100), (15, DRUM_CLAP, 80),
    # Hi-hats: steady 8ths
    (0, DRUM_CLOSED_HH, 70), (2, DRUM_CLOSED_HH, 55),
    (4, DRUM_CLOSED_HH, 70), (6, DRUM_CLOSED_HH, 55),
    (8, DRUM_CLOSED_HH, 70), (10, DRUM_CLOSED_HH, 55),
    (12, DRUM_CLOSED_HH, 70), (14, DRUM_CLOSED_HH, 55),
    # Open hat on offbeat
    (6, DRUM_OPEN_HH, 65), (14, DRUM_OPEN_HH, 65),
]

_DRUM_PATTERNS: dict[str, list[tuple[int, int, int]]] = {
    "rnb": _RNB_DRUM_BASE,
    "trap": _TRAP_DRUM_BASE,
    "pop": _POP_DRUM_BASE,
    "drill": _DRILL_DRUM_BASE,
    "house": _HOUSE_DRUM_BASE,
    "afrobeats": _AFROBEATS_DRUM_BASE,
    "lofi": _LOFI_DRUM_BASE,
    "reggaeton": _REGGAETON_DRUM_BASE,
}


def generate_drum_pattern(
    style: str = "rnb",
    bars: int = 4,
    tempo: int = 128,  # noqa: ARG001 — reserved for future tempo-dependent variations
    humanize: bool = True,
) -> list[MidiNote]:
    """Generate a drum pattern.

    Args:
        style: 'rnb', 'trap', 'pop', 'drill', 'house', 'afrobeats', 'lofi', or 'reggaeton'.
        bars: Number of bars to generate.
        tempo: BPM (reserved for future velocity/swing adjustments).
        humanize: Add slight velocity variation.

    Returns:
        List of MidiNote dicts.
    """
    base = _DRUM_PATTERNS.get(style, _DRUM_PATTERNS["rnb"])
    step_duration = 0.25  # 1/16th note in beats
    notes: list[MidiNote] = []

    for bar in range(bars):
        bar_offset = bar * 4.0  # 4 beats per bar
        for step, pitch, vel_base in base:
            vel = vel_base
            if humanize:
                vel = max(1, min(127, vel_base + random.randint(-8, 8)))
            time = bar_offset + step * step_duration
            notes.append({
                "pitch": pitch,
                "time": time,
                "duration": step_duration,
                "velocity": vel,
            })

    return notes


# --- Common chord progressions ---

# Pre-built progressions: name → list of chord suffixes relative to key
# These are applied to a key (e.g., key="C", minor → Cm, Ab, Eb, Bb)
COMMON_PROGRESSIONS: dict[str, dict[str, Any]] = {
    "i_VI_III_VII": {
        "name": "i-VI-III-VII (R&B classic)",
        "degrees": [0, 5, 2, 6],
        "scale": "minor",
        "description": "The Weeknd, Drake. Dark, moody R&B.",
    },
    "backdoor": {
        "name": "Backdoor Progression (iv7-bVII7-I)",
        "semitones": [5, 10, 0],
        "chord_suffixes": ["m7", "7", ""],
        "description": "Jazz/neo-soul surprise resolution. iv7→bVII7→I (e.g., Fm7-Bb7-C).",
    },
    "turnaround": {
        "name": "Turnaround (vi-ii-V-I)",
        "degrees": [5, 1, 4, 0],
        "scale": "major",
        "description": "Jazz/R&B turnaround. Classic cycle-of-fifths motion.",
    },
    "blues_12bar": {
        "name": "12-Bar Blues",
        "degrees_12": [0, 0, 0, 0, 3, 3, 0, 0, 4, 3, 0, 0],
        "scale": "blues",
        "description": "I-I-I-I, IV-IV-I-I, V-IV-I-I. Foundation of blues/rock.",
    },
    "pop_4chord": {
        "name": "Pop 4-Chord (I-V-vi-IV)",
        "degrees": [0, 4, 5, 3],
        "scale": "major",
        "description": "Most popular pop progression. Uplifting, familiar.",
    },
    "andalusian": {
        "name": "Andalusian Cadence (i-bVII-bVI-V)",
        "degrees": [0, 6, 5, 4],
        "scale": "minor",
        "description": "Flamenco/Latin. Descending minor progression with major V.",
    },
    "trap_dark": {
        "name": "Dark Trap (i-bVI-bVII-i)",
        "degrees": [0, 5, 6, 0],
        "scale": "minor",
        "description": "Dark, ominous. Common in trap and drill.",
    },
    "ii_V_I": {
        "name": "ii-V-I (Jazz/Lo-fi)",
        "degrees": [1, 4, 0],
        "chord_suffixes": ["m7", "7", "maj7"],
        "scale": "major",
        "description": "Foundation of jazz harmony. Dm7-G7-Cmaj7.",
    },
    "singer_songwriter": {
        "name": "vi-IV-I-V (Singer/Songwriter)",
        "degrees": [5, 3, 0, 4],
        "scale": "major",
        "description": "Am-F-C-G. Emotional, widely used since 2000s.",
    },
    "hopscotch": {
        "name": "IV-V-vi-I (Hopscotch)",
        "degrees": [3, 4, 5, 0],
        "scale": "major",
        "description": "F-G-Am-C. Modern pop since 2010s.",
    },
    "doo_wop": {
        "name": "I-vi-IV-V (Doo-Wop)",
        "degrees": [0, 5, 3, 4],
        "scale": "major",
        "description": "C-Am-F-G. Classic 50s/60s, still used in ballads.",
    },
    "trap_minor_loop": {
        "name": "i-iv-VII-III (Trap Minor)",
        "degrees": [0, 3, 6, 2],
        "scale": "minor",
        "description": "Am-Dm-G-C. Dark minor loop for trap/hip-hop.",
    },
    "country_classic": {
        "name": "I-IV-V-I (Country/Rock Classic)",
        "degrees": [0, 3, 4, 0],
        "scale": "major",
        "description": "C-F-G-C. Simplest and most universal progression.",
    },
    "gospel_iv_to_iv": {
        "name": "I-IV-iv-I (Gospel Borrowed Chord)",
        "semitones": [0, 5, 5, 0],
        "chord_suffixes": ["", "", "m", ""],
        "description": "C-F-Fm-C. IV→iv borrowed chord creates nostalgia/emotion.",
    },
    "rnb_extended": {
        "name": "vi7-ii7-V7-Imaj7 (R&B Extended Turnaround)",
        "degrees": [5, 1, 4, 0],
        "chord_suffixes": ["m7", "m7", "7", "maj7"],
        "scale": "major",
        "description": "Am7-Dm7-G7-Cmaj7. Rich jazz-influenced R&B/neo-soul.",
    },
    "edm_anthem": {
        "name": "I-V-vi-IV (EDM Anthem)",
        "degrees": [0, 4, 5, 3],
        "scale": "major",
        "description": "Same as pop_4chord. Most anthemic EDM progression.",
    },
    "neo_soul_dorian": {
        "name": "i7-IV7 (Neo-Soul Dorian Vamp)",
        "semitones": [0, 5],
        "chord_suffixes": ["m7", "7"],
        "description": "Cm7-F7. Dorian two-chord vamp. Erykah Badu, D'Angelo.",
    },
    "reggaeton_dembow": {
        "name": "i-VI-III-VII (Reggaeton)",
        "degrees": [0, 5, 2, 6],
        "scale": "minor",
        "description": "Bm-G-D-A. Same as R&B classic but with Dembow rhythm.",
    },
    "lofi_jazz": {
        "name": "ii7-V7-Imaj7-vi7 (Lo-fi Jazz Loop)",
        "degrees": [1, 4, 0, 5],
        "chord_suffixes": ["m7", "7", "maj7", "m7"],
        "scale": "major",
        "description": "Dm7-G7-Cmaj7-Am7. Classic lo-fi hip-hop loop.",
    },
    "phrygian_dark": {
        "name": "i-bII-bVII-i (Phrygian Dark)",
        "semitones": [0, 1, 10, 0],
        "chord_suffixes": ["m", "", "", "m"],
        "description": "Am-Bb-G-Am. Phrygian darkness. Metal, flamenco, dark trap.",
    },
}


def get_progression_chords(
    key: str = "C",
    progression: str = "i_VI_III_VII",
    octave: int = 4,
) -> list[str]:
    """Get chord names for a common progression in a given key.

    Args:
        key: Root note (e.g., 'C', 'F#').
        progression: Progression name from COMMON_PROGRESSIONS.
        octave: Not used for chord names, kept for API consistency.

    Returns:
        List of chord name strings (e.g., ['Cm', 'Ab', 'Eb', 'Bb']).
    """
    _ = octave  # unused
    prog = COMMON_PROGRESSIONS.get(progression)
    if prog is None:
        return []

    scale_type = prog.get("scale", "minor")
    intervals = SCALE_INTERVALS.get(scale_type, SCALE_INTERVALS["minor"])
    root_semitone = NOTE_MAP.get(key, 0)

    # Reverse lookup: semitone → note name (prefer sharps)
    semitone_to_name = {v: k for k, v in NOTE_MAP.items() if "#" not in k}
    semitone_to_name.update({v: k for k, v in NOTE_MAP.items()})

    if "semitones" in prog:
        # Absolute semitone offsets from root (for borrowed/chromatic chords)
        semitones = prog["semitones"]
        suffixes = prog.get("chord_suffixes")
        chords: list[str] = []
        for i, st in enumerate(semitones):
            note_semitone = (root_semitone + st) % 12
            note_name = semitone_to_name.get(note_semitone, "C")
            suffix = suffixes[i] if suffixes and i < len(suffixes) else ""
            chords.append(f"{note_name}{suffix}")
        return chords

    if "degrees" in prog:
        degrees = prog["degrees"]
        suffixes = prog.get("chord_suffixes")
        chords = []
        for i, deg in enumerate(degrees):
            note_semitone = (root_semitone + intervals[deg % len(intervals)]) % 12
            note_name = semitone_to_name.get(note_semitone, "C")
            if suffixes and i < len(suffixes):
                chords.append(f"{note_name}{suffixes[i]}")
            elif scale_type == "minor" and deg in (0, 1, 3):
                chords.append(f"{note_name}m")
            elif scale_type == "major" and deg in (1, 2, 5):
                chords.append(f"{note_name}m")
            else:
                chords.append(note_name)
        return chords

    if "degrees_12" in prog:
        degrees_12 = prog["degrees_12"]
        chords = []
        for deg in degrees_12:
            note_semitone = (root_semitone + intervals[deg % len(intervals)]) % 12
            note_name = semitone_to_name.get(note_semitone, "C")
            chords.append(note_name)
        return chords

    return []


def list_progressions() -> list[dict[str, str]]:
    """List all available common chord progressions.

    Returns:
        List of dicts with 'name', 'key', and 'description'.
    """
    return [
        {"key": k, "name": v["name"], "description": v["description"]}
        for k, v in COMMON_PROGRESSIONS.items()
    ]


# --- Bass lines ---


def generate_bass_line(
    key: str = "C",
    scale: str = "minor",
    chord_progression: list[str] | None = None,
    bars: int = 4,
    octave: int = 2,
    style: str = "rnb",
) -> list[MidiNote]:
    """Generate a bass line following a chord progression.

    Args:
        key: Root note (e.g., 'C', 'F#').
        scale: Scale type (e.g., 'minor', 'dorian').
        chord_progression: List of chord names per bar (e.g., ['Cm', 'Ab', 'Eb', 'Bb']).
            If None, uses i-VI-III-VII in the given key.
        bars: Number of bars.
        octave: Bass octave (default 2).
        style: 'rnb' or 'simple'.

    Returns:
        List of MidiNote dicts.
    """
    scale_pitches = _build_scale(key, scale, octave)
    if not scale_pitches:
        return []

    # Default R&B progression: i - VI - III - VII (in minor)
    if chord_progression is None:
        root_midi = _note_to_midi(key, octave)
        intervals = SCALE_INTERVALS.get(scale, SCALE_INTERVALS["minor"])
        chord_roots = [root_midi + intervals[i % len(intervals)] for i in [0, 5, 2, 6]]
    else:
        chord_roots = []
        for chord_str in chord_progression:
            root_name, _ = _parse_chord(chord_str)
            chord_roots.append(_note_to_midi(root_name, octave))

    notes: list[MidiNote] = []

    for bar in range(bars):
        root = chord_roots[bar % len(chord_roots)]
        bar_offset = bar * 4.0

        if style == "simple":
            # Whole note bass
            notes.append({"pitch": root, "time": bar_offset, "duration": 4.0, "velocity": 95})
        else:
            # R&B syncopated bass pattern
            # Beat 1: root (long)
            notes.append({"pitch": root, "time": bar_offset, "duration": 1.5, "velocity": 100})
            # Beat 2.5: octave up
            oct_up = min(127, root + 12)
            notes.append({"pitch": oct_up, "time": bar_offset + 1.5, "duration": 0.5, "velocity": 80})
            # Beat 3: root again
            notes.append({"pitch": root, "time": bar_offset + 2.0, "duration": 1.0, "velocity": 90})
            # Beat 4: passing tone (5th above root)
            fifth = min(127, root + 7)
            if fifth in scale_pitches or any(abs(fifth - p) <= 1 for p in scale_pitches):
                notes.append({"pitch": fifth, "time": bar_offset + 3.0, "duration": 0.75, "velocity": 75})
            else:
                notes.append({"pitch": root, "time": bar_offset + 3.0, "duration": 0.75, "velocity": 75})

    return notes


# --- Chord voicings ---


def generate_chord_voicing(
    chord: str = "Cm7",
    octave: int = 4,
    style: str = "spread",
) -> list[MidiNote]:
    """Generate MIDI notes for a chord voicing (single hit at time=0).

    Args:
        chord: Chord name (e.g., 'Cm7', 'Fmaj7', 'Ab').
        octave: Root octave.
        style: 'spread' (wide voicing) or 'close' (close position).

    Returns:
        List of MidiNote dicts (all at time=0.0, caller sets actual time).
    """
    root_name, quality = _parse_chord(chord)
    root_midi = _note_to_midi(root_name, octave)
    intervals = CHORD_INTERVALS.get(quality, CHORD_INTERVALS["maj"])

    pitches: list[int] = []
    for i, interval in enumerate(intervals):
        p = root_midi + interval
        # Spread voicing: move some notes up an octave
        if style == "spread" and i % 2 == 1:
            p += 12
        pitches.append(max(0, min(127, p)))

    return [
        {"pitch": p, "time": 0.0, "duration": 4.0, "velocity": 80}
        for p in pitches
    ]


def _voice_lead(prev_pitches: list[int], next_pitches: list[int]) -> list[int]:
    """Apply voice leading: move each voice to nearest available pitch.

    Keeps root (first pitch) in place; upper voices find closest match
    from next chord, minimizing total movement.
    """
    if not prev_pitches or not next_pitches:
        return next_pitches

    result: list[int] = []
    # Build set of available target pitch classes
    target_classes = [p % 12 for p in next_pitches]

    for i, prev_p in enumerate(prev_pitches):
        if i >= len(next_pitches):
            break
        target_class = target_classes[i % len(target_classes)]
        # Find nearest octave placement of target_class to prev_p
        base = (prev_p // 12) * 12 + target_class
        candidates = [base - 12, base, base + 12]
        best = min(candidates, key=lambda c: abs(c - prev_p))
        result.append(max(0, min(127, best)))

    return result


def generate_chord_progression(
    chords: list[str],
    bars: int = 4,
    octave: int = 4,
    style: str = "spread",
    rhythm: str = "whole",
    voice_leading: bool = True,
) -> list[MidiNote]:
    """Generate a full chord progression over multiple bars.

    Args:
        chords: List of chord names (e.g., ['Cm7', 'Abmaj7', 'Eb', 'Bb']).
        bars: Number of bars.
        octave: Root octave.
        style: Voicing style ('spread' or 'close').
        rhythm: 'whole' (one chord per bar) or 'half' (2 hits per bar).
        voice_leading: If True, minimize voice movement between chords.

    Returns:
        List of MidiNote dicts.
    """
    notes: list[MidiNote] = []
    prev_pitches: list[int] = []

    for bar in range(bars):
        chord_str = chords[bar % len(chords)]
        bar_offset = bar * 4.0
        voicing = generate_chord_voicing(chord_str, octave, style)
        current_pitches = [n["pitch"] for n in voicing]

        if voice_leading and prev_pitches and len(current_pitches) == len(prev_pitches):
            current_pitches = _voice_lead(prev_pitches, current_pitches)

        prev_pitches = current_pitches

        if rhythm == "half":
            for p in current_pitches:
                notes.append({"pitch": p, "time": bar_offset, "duration": 2.0, "velocity": 80})
                notes.append({"pitch": p, "time": bar_offset + 2.0, "duration": 2.0, "velocity": 80})
        else:
            for p in current_pitches:
                notes.append({"pitch": p, "time": bar_offset, "duration": 4.0, "velocity": 80})

    return notes


# --- Melody generation ---


def generate_melody(
    key: str = "C",
    scale: str = "minor",
    bars: int = 4,
    style: str = "rnb",
    octave: int = 5,
    contour: str = "arch",
) -> list[MidiNote]:
    """Generate a melody line with intelligent note selection.

    Uses scale-constrained movement with contour shaping, passing tones,
    and neighbor tones for musically coherent phrases.

    Args:
        key: Root note.
        scale: Scale type.
        bars: Number of bars.
        style: 'rnb' (syncopated) or 'simple' (straight 8ths).
        octave: Melody octave.
        contour: Melodic contour shape:
            'arch' — rise then fall (classic pop/R&B),
            'descending' — gradual descent,
            'ascending' — gradual rise,
            'wave' — oscillating up and down,
            'flat' — stay near center (minimal movement).

    Returns:
        List of MidiNote dicts.
    """
    scale_pitches = _build_scale(key, scale, octave)
    if not scale_pitches:
        return []

    # R&B rhythmic cells (time_offset_in_bar, duration) — 1 bar = 4 beats
    rnb_rhythms: list[list[tuple[float, float]]] = [
        [(0.0, 1.0), (1.0, 0.5), (1.5, 1.0), (2.5, 1.5)],
        [(0.0, 1.5), (1.5, 0.5), (2.0, 1.0), (3.0, 0.75)],
        [(0.5, 1.0), (1.5, 1.0), (2.5, 0.5), (3.0, 1.0)],
        [(0.0, 0.75), (0.75, 0.75), (1.5, 1.0), (2.5, 1.5)],
    ]

    simple_rhythms: list[list[tuple[float, float]]] = [
        [(0.0, 0.5), (0.5, 0.5), (1.0, 0.5), (1.5, 0.5),
         (2.0, 0.5), (2.5, 0.5), (3.0, 0.5), (3.5, 0.5)],
    ]

    rhythms = rnb_rhythms if style == "rnb" else simple_rhythms

    notes: list[MidiNote] = []
    mid = len(scale_pitches) // 2
    pitch_idx = mid

    total_events = 0
    for bar in range(bars):
        rhythm = random.choice(rhythms)
        total_events += len(rhythm)

    # Build contour targets for the whole melody
    contour_targets = _build_contour(contour, total_events, mid, len(scale_pitches))

    event_i = 0
    for bar in range(bars):
        bar_offset = bar * 4.0
        rhythm = random.choice(rhythms)

        for time_off, duration in rhythm:
            target = contour_targets[min(event_i, len(contour_targets) - 1)]

            # Move toward contour target with some randomness
            diff = target - pitch_idx
            if abs(diff) > 1:
                step = 1 if diff > 0 else -1
                if random.random() < 0.3:
                    step += random.choice([-1, 0, 1])
            else:
                step = random.randint(-1, 1)

            pitch_idx = max(0, min(len(scale_pitches) - 1, pitch_idx + step))
            pitch = scale_pitches[pitch_idx]

            # Neighbor tone: short chromatic approach (20% chance on short notes)
            if duration <= 0.5 and random.random() < 0.2 and time_off > 0:
                neighbor_pitch = pitch + random.choice([-1, 1])
                neighbor_pitch = max(0, min(127, neighbor_pitch))
                notes.append({
                    "pitch": neighbor_pitch,
                    "time": bar_offset + time_off,
                    "duration": duration * 0.4,
                    "velocity": random.randint(55, 80),
                })
                # Main note follows as resolution
                notes.append({
                    "pitch": pitch,
                    "time": bar_offset + time_off + duration * 0.4,
                    "duration": duration * 0.6,
                    "velocity": random.randint(75, 105),
                })
            else:
                vel = random.randint(70, 105)
                notes.append({
                    "pitch": pitch,
                    "time": bar_offset + time_off,
                    "duration": duration,
                    "velocity": vel,
                })

            event_i += 1

    return notes


def _build_contour(
    contour: str, length: int, mid: int, scale_len: int,
) -> list[int]:
    """Build a list of target scale indices following a contour shape."""
    high = min(scale_len - 1, mid + 4)
    low = max(0, mid - 4)
    targets: list[int] = []

    for i in range(length):
        t = i / max(length - 1, 1)  # 0.0 → 1.0
        if contour == "ascending":
            targets.append(int(low + (high - low) * t))
        elif contour == "descending":
            targets.append(int(high - (high - low) * t))
        elif contour == "wave":
            wave = math.sin(t * math.pi * 2)
            targets.append(int(mid + (high - mid) * wave))
        elif contour == "flat":
            targets.append(mid)
        else:  # "arch" default
            arch = 1.0 - (2.0 * t - 1.0) ** 2
            targets.append(int(low + (high - low) * arch))

    return targets
