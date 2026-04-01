"""Mixing and mastering templates with genre-aware plugin chains.

Templates reference real plugins the user owns (FabFilter, Valhalla, Soundtoys, etc.)
and provide ordered effect chains with suggested starting settings.
"""

from __future__ import annotations

import copy
from typing import Any

from src.shared.logger import get_logger

logger = get_logger(__name__)

# --- Mixing Templates (per track type) ---

MIXING_TEMPLATES: dict[str, list[dict[str, Any]]] = {
    "vocal": [
        {
            "step": 1,
            "role": "pitch_correction",
            "plugins": ["Auto-Tune Pro", "Melodyne"],
            "settings": {"retune_speed": "medium", "humanize": 50},
            "notes": "Subtle pitch correction. For The Weeknd style, moderate retune speed.",
        },
        {
            "step": 2,
            "role": "subtractive_eq",
            "plugins": ["FabFilter Pro-Q 3"],
            "settings": {"high_pass": "80Hz 24dB/oct", "cut_mud": "250Hz -3dB Q2", "cut_harsh": "3kHz -2dB Q3"},
            "notes": "Clean up low end rumble and boxy mids.",
        },
        {
            "step": 3,
            "role": "de-esser",
            "plugins": ["FabFilter Pro-DS"],
            "settings": {"frequency": "6-8kHz", "threshold": "-20dB", "range": "6dB"},
            "notes": "Tame sibilance before compression.",
        },
        {
            "step": 4,
            "role": "compression",
            "plugins": ["FabFilter Pro-C 2", "Softube FET Comp", "Softube TLA-100A"],
            "settings": {"ratio": "3:1", "attack": "10ms", "release": "auto", "gain_reduction": "3-6dB"},
            "notes": "Smooth vocal dynamics. TLA-100A for warm tube compression.",
        },
        {
            "step": 5,
            "role": "saturation",
            "plugins": ["Soundtoys Decapitator", "FabFilter Saturn 2"],
            "settings": {"drive": "low", "style": "tape", "mix": "20-30%"},
            "notes": "Add warmth and presence. Subtle parallel saturation.",
        },
        {
            "step": 6,
            "role": "additive_eq",
            "plugins": ["FabFilter Pro-Q 3"],
            "settings": {"air": "12kHz +2dB shelf", "presence": "4kHz +1.5dB Q2"},
            "notes": "Boost air and presence after compression.",
        },
        {
            "step": 7,
            "role": "dynamic_eq",
            "plugins": ["soothe2", "FabFilter Pro-Q 3 (dynamic)"],
            "settings": {"target": "resonances", "depth": "moderate"},
            "notes": "Tame resonant frequencies dynamically.",
        },
        {
            "step": 8,
            "role": "reverb",
            "plugins": ["Valhalla VintageVerb", "FabFilter Pro-R"],
            "settings": {"type": "plate", "decay": "1.5-2s", "pre_delay": "30ms", "mix": "15-25%"},
            "notes": "Plate reverb for modern R&B vocal space.",
        },
        {
            "step": 9,
            "role": "delay",
            "plugins": ["Valhalla Delay", "Soundtoys EchoBoy"],
            "settings": {"time": "1/4 note", "feedback": "20%", "mix": "10-15%"},
            "notes": "Subtle rhythmic delay for depth.",
        },
    ],
    "drums": [
        {
            "step": 1,
            "role": "eq",
            "plugins": ["FabFilter Pro-Q 3"],
            "settings": {"kick_sub": "50Hz +3dB", "kick_click": "4kHz +2dB", "snare_body": "200Hz +2dB"},
            "notes": "Shape individual drum elements.",
        },
        {
            "step": 2,
            "role": "compression",
            "plugins": ["FabFilter Pro-C 2"],
            "settings": {"ratio": "4:1", "attack": "fast", "release": "auto", "gain_reduction": "4-6dB"},
            "notes": "Glue the drum bus together.",
        },
        {
            "step": 3,
            "role": "saturation",
            "plugins": ["Soundtoys Decapitator", "FabFilter Saturn 2"],
            "settings": {"drive": "medium", "style": "punchy", "mix": "30-50%"},
            "notes": "Add grit and punch to drums.",
        },
        {
            "step": 4,
            "role": "transient_shaping",
            "plugins": ["Neutron Transient Shaper"],
            "settings": {"attack": "+10%", "sustain": "-5%"},
            "notes": "Enhance attack for punchy drums.",
        },
    ],
    "bass": [
        {
            "step": 1,
            "role": "eq",
            "plugins": ["FabFilter Pro-Q 3"],
            "settings": {"high_pass": "30Hz", "sub": "60Hz +2dB", "cut_mud": "200-300Hz -2dB"},
            "notes": "Clean low end, boost sub fundamentals.",
        },
        {
            "step": 2,
            "role": "compression",
            "plugins": ["FabFilter Pro-C 2", "Softube FET Comp"],
            "settings": {"ratio": "4:1", "attack": "5ms", "release": "fast", "gain_reduction": "4-6dB"},
            "notes": "Control bass dynamics tightly.",
        },
        {
            "step": 3,
            "role": "saturation",
            "plugins": ["FabFilter Saturn 2", "Soundtoys Decapitator"],
            "settings": {"drive": "medium", "mix": "40%", "band": "harmonics above 200Hz"},
            "notes": "Generate upper harmonics so bass translates on small speakers.",
        },
        {
            "step": 4,
            "role": "multiband_compression",
            "plugins": ["FabFilter Pro-MB"],
            "settings": {"bands": "sub/low/mid", "ratio": "3:1"},
            "notes": "Even out bass frequency balance.",
        },
    ],
    "guitar": [
        {
            "step": 1,
            "role": "eq",
            "plugins": ["FabFilter Pro-Q 3"],
            "settings": {"high_pass": "80Hz", "cut_mud": "300Hz -2dB", "presence": "3-5kHz +2dB"},
            "notes": "Clean up and add clarity.",
        },
        {
            "step": 2,
            "role": "compression",
            "plugins": ["FabFilter Pro-C 2"],
            "settings": {"ratio": "3:1", "attack": "15ms", "release": "auto"},
            "notes": "Smooth dynamics while preserving transients.",
        },
        {
            "step": 3,
            "role": "reverb",
            "plugins": ["Valhalla VintageVerb"],
            "settings": {"type": "room", "decay": "1-1.5s", "mix": "20%"},
            "notes": "Natural room ambiance.",
        },
    ],
    "synth": [
        {
            "step": 1,
            "role": "eq",
            "plugins": ["FabFilter Pro-Q 3"],
            "settings": {"high_pass": "60Hz", "cut_harsh": "2-4kHz -2dB"},
            "notes": "Remove sub rumble, tame harshness.",
        },
        {
            "step": 2,
            "role": "compression",
            "plugins": ["FabFilter Pro-C 2"],
            "settings": {"ratio": "2:1", "attack": "20ms", "release": "auto"},
            "notes": "Light compression for consistency.",
        },
        {
            "step": 3,
            "role": "stereo_width",
            "plugins": ["iZotope Ozone Imager"],
            "settings": {"width": "+15%", "band": "above 300Hz"},
            "notes": "Widen synth in stereo field, keep low end mono.",
        },
        {
            "step": 4,
            "role": "reverb",
            "plugins": ["Valhalla VintageVerb"],
            "settings": {"type": "hall", "decay": "2-3s", "mix": "20-30%"},
            "notes": "Spacious reverb for atmospheric synths.",
        },
        {
            "step": 5,
            "role": "delay",
            "plugins": ["Valhalla Delay", "Soundtoys EchoBoy"],
            "settings": {"time": "1/8 dotted", "feedback": "25%", "mix": "15%"},
            "notes": "Rhythmic delay for movement.",
        },
    ],
    "master": [
        {
            "step": 1,
            "role": "eq",
            "plugins": ["FabFilter Pro-Q 3"],
            "settings": {"high_pass": "20Hz", "low_shelf": "100Hz +1dB", "air": "12kHz +1dB shelf"},
            "notes": "Gentle tonal shaping on master bus.",
        },
        {
            "step": 2,
            "role": "compression",
            "plugins": ["FabFilter Pro-C 2", "SSL Bus Compressor"],
            "settings": {"ratio": "2:1", "attack": "30ms", "release": "auto", "gain_reduction": "1-2dB"},
            "notes": "Glue compression. Very subtle.",
        },
        {
            "step": 3,
            "role": "multiband_compression",
            "plugins": ["FabFilter Pro-MB"],
            "settings": {"bands": 4, "ratio": "1.5:1", "gain_reduction": "1-2dB per band"},
            "notes": "Even frequency balance across spectrum.",
        },
        {
            "step": 4,
            "role": "stereo_imaging",
            "plugins": ["iZotope Ozone Imager"],
            "settings": {"low_mono_below": "200Hz", "mid_width": "slight_widen"},
            "notes": "Mono low end, widen mids/highs.",
        },
        {
            "step": 5,
            "role": "limiter",
            "plugins": ["FabFilter Pro-L 2"],
            "settings": {"target_lufs": -14.0, "ceiling": "-1.0dB", "style": "modern"},
            "notes": "Final limiting to target loudness.",
        },
    ],
}

# --- Genre session templates ---

GENRE_TEMPLATES: dict[str, dict[str, Any]] = {
    "rnb_modern": {
        "name": "Modern R&B / The Weeknd Style",
        "bpm_range": [80, 120],
        "time_signature": "4/4",
        "key_suggestions": ["Cm", "Dm", "Am", "Fm", "Gm"],
        "tracks": [
            {"name": "Drums", "type": "drums", "instruments": ["XO", "Ableton Drum Rack"]},
            {"name": "808 Bass", "type": "bass", "instruments": ["Serum", "Vital"]},
            {"name": "Pad", "type": "synth", "instruments": ["Omnisphere", "Serum", "Vital"]},
            {"name": "Lead Synth", "type": "synth", "instruments": ["Serum", "Vital"]},
            {"name": "Keys", "type": "synth", "instruments": ["Keyscape", "Arturia"]},
            {"name": "Vocal", "type": "vocal", "instruments": []},
            {"name": "Vocal FX", "type": "vocal", "instruments": []},
            {"name": "Guitar", "type": "guitar", "instruments": []},
        ],
        "master_chain": "master",
        "notes": "Dark, atmospheric, futuristic. Heavy 808s, lush pads, crisp hats. "
                 "Vocal processing: pitch correction + reverb + delay.",
    },
    "pop": {
        "name": "Pop",
        "bpm_range": [100, 130],
        "time_signature": "4/4",
        "key_suggestions": ["C", "G", "D", "A", "E"],
        "tracks": [
            {"name": "Drums", "type": "drums", "instruments": ["XO", "Ableton Drum Rack"]},
            {"name": "Bass", "type": "bass", "instruments": ["Serum", "Trilian"]},
            {"name": "Synth Pad", "type": "synth", "instruments": ["Omnisphere", "Vital"]},
            {"name": "Synth Lead", "type": "synth", "instruments": ["Serum"]},
            {"name": "Piano", "type": "synth", "instruments": ["Keyscape"]},
            {"name": "Vocal", "type": "vocal", "instruments": []},
        ],
        "master_chain": "master",
        "notes": "Clean, bright, punchy. Emphasis on vocal and rhythm.",
    },
    "trap": {
        "name": "Trap",
        "bpm_range": [130, 160],
        "time_signature": "4/4",
        "key_suggestions": ["Cm", "Gm", "Dm", "Am"],
        "tracks": [
            {"name": "Drums (Hats)", "type": "drums", "instruments": ["XO"]},
            {"name": "Drums (Kick/Snare)", "type": "drums", "instruments": ["Ableton Drum Rack"]},
            {"name": "808", "type": "bass", "instruments": ["Serum", "Vital"]},
            {"name": "Melody", "type": "synth", "instruments": ["Omnisphere", "Serum"]},
            {"name": "Pad", "type": "synth", "instruments": ["Vital", "Omnisphere"]},
            {"name": "Vocal", "type": "vocal", "instruments": []},
        ],
        "master_chain": "master",
        "notes": "Hard 808s, fast hats, dark melodies. Half-time feel.",
    },
    "lofi_hiphop": {
        "name": "Lo-fi Hip Hop",
        "bpm_range": [70, 90],
        "time_signature": "4/4",
        "key_suggestions": ["Fm", "Dm", "Am", "Cm"],
        "tracks": [
            {"name": "Drums", "type": "drums", "instruments": ["XO", "Ableton Drum Rack"]},
            {"name": "Bass", "type": "bass", "instruments": ["Trilian", "Serum"]},
            {"name": "Keys", "type": "synth", "instruments": ["Keyscape"]},
            {"name": "Guitar", "type": "guitar", "instruments": []},
            {"name": "Texture", "type": "synth", "instruments": ["Omnisphere", "Vital"]},
        ],
        "master_chain": "master",
        "notes": "Warm, dusty, nostalgic. Use RC-20 on everything. Vinyl crackle, tape wobble.",
    },
    "dark_rnb": {
        "name": "Dark R&B / The Weeknd",
        "bpm_range": [80, 110],
        "time_signature": "4/4",
        "key_suggestions": ["Cm", "Bbm", "Fm", "Gm", "Dm"],
        "tracks": [
            {"name": "Drums", "type": "drums", "instruments": ["XO", "Ableton Drum Rack"]},
            {"name": "808 Bass", "type": "bass", "instruments": ["Serum", "Vital"]},
            {"name": "Dark Pad", "type": "synth", "instruments": ["Omnisphere", "Vital"]},
            {"name": "Lead Synth", "type": "synth", "instruments": ["Serum"]},
            {"name": "Keys", "type": "synth", "instruments": ["Keyscape"]},
            {"name": "Vocal", "type": "vocal", "instruments": []},
            {"name": "Vocal FX", "type": "vocal", "instruments": []},
            {"name": "Atmosphere", "type": "synth", "instruments": ["Omnisphere", "Vital"]},
        ],
        "master_chain": "master",
        "notes": "Dark, atmospheric, futuristic. Heavy detuned 808s, lush dark pads, "
                 "crisp hats. Vocal layers with heavy reverb and pitch effects. "
                 "Minor keys, chromatic passing tones. Sidechain on pads.",
    },
    "neo_soul": {
        "name": "Neo Soul",
        "bpm_range": [75, 100],
        "time_signature": "4/4",
        "key_suggestions": ["Dm", "Am", "Fm", "Cm", "Gm"],
        "tracks": [
            {"name": "Drums", "type": "drums", "instruments": ["XO", "Ableton Drum Rack"]},
            {"name": "Bass", "type": "bass", "instruments": ["Trilian", "Keyscape"]},
            {"name": "Rhodes/Wurli", "type": "synth", "instruments": ["Keyscape", "Arturia"]},
            {"name": "Guitar", "type": "guitar", "instruments": []},
            {"name": "Pad", "type": "synth", "instruments": ["Omnisphere"]},
            {"name": "Vocal", "type": "vocal", "instruments": []},
            {"name": "Strings", "type": "synth", "instruments": ["Omnisphere"]},
        ],
        "master_chain": "master",
        "notes": "Warm, organic, jazzy. Extended chords (9ths, 11ths, 13ths). "
                 "Rhodes/Wurlitzer is central. Live bass feel. Minimal processing, "
                 "natural dynamics. RC-20 for vintage warmth.",
    },
    "drill": {
        "name": "UK Drill",
        "bpm_range": [140, 150],
        "time_signature": "4/4",
        "key_suggestions": ["Cm", "Gm", "Fm", "Bbm"],
        "tracks": [
            {"name": "Drums (Hats)", "type": "drums", "instruments": ["XO"]},
            {"name": "Drums (Kick/Snare)", "type": "drums", "instruments": ["Ableton Drum Rack"]},
            {"name": "808", "type": "bass", "instruments": ["Serum", "Vital"]},
            {"name": "Piano Lead", "type": "synth", "instruments": ["Keyscape"]},
            {"name": "Strings/Pad", "type": "synth", "instruments": ["Omnisphere"]},
            {"name": "Vocal", "type": "vocal", "instruments": []},
        ],
        "master_chain": "master",
        "notes": "Dark minor keys, sliding 808s, rapid hi-hat rolls with triplet variations. "
                 "Piano or string melodies. BPM ~140-150 with half-time feel.",
    },
    "house": {
        "name": "House",
        "bpm_range": [120, 130],
        "time_signature": "4/4",
        "key_suggestions": ["Am", "Cm", "Dm", "Fm", "Gm"],
        "tracks": [
            {"name": "Drums", "type": "drums", "instruments": ["Ableton Drum Rack"]},
            {"name": "Bass", "type": "bass", "instruments": ["Serum", "Vital", "Diva"]},
            {"name": "Chord Stab", "type": "synth", "instruments": ["Serum", "Diva"]},
            {"name": "Pad", "type": "synth", "instruments": ["Omnisphere", "Vital"]},
            {"name": "Lead", "type": "synth", "instruments": ["Serum"]},
            {"name": "Vocal Chop", "type": "vocal", "instruments": []},
            {"name": "FX/Riser", "type": "synth", "instruments": ["Serum", "Vital"]},
        ],
        "master_chain": "master",
        "notes": "Four-on-the-floor kick, off-beat hats, groovy bassline. "
                 "Chord stabs and vocal chops. Build-ups with risers and filter sweeps.",
    },
    "afrobeats": {
        "name": "Afrobeats",
        "bpm_range": [95, 115],
        "time_signature": "4/4",
        "key_suggestions": ["Cm", "Dm", "Am", "Gm", "Fm"],
        "tracks": [
            {"name": "Drums", "type": "drums", "instruments": ["XO", "Ableton Drum Rack"]},
            {"name": "Percussion", "type": "drums", "instruments": ["Ableton Drum Rack"]},
            {"name": "Bass", "type": "bass", "instruments": ["Trilian", "Serum"]},
            {"name": "Guitar", "type": "guitar", "instruments": []},
            {"name": "Keys", "type": "synth", "instruments": ["Keyscape"]},
            {"name": "Pad", "type": "synth", "instruments": ["Omnisphere"]},
            {"name": "Vocal", "type": "vocal", "instruments": []},
        ],
        "master_chain": "master",
        "notes": "Bouncy kick pattern, layered percussion (congas, shakers), "
                 "log drum fills. Clean guitar riffs, bright keys. Vocal melodies are central.",
    },
    "reggaeton": {
        "name": "Reggaeton",
        "bpm_range": [85, 100],
        "time_signature": "4/4",
        "key_suggestions": ["Am", "Dm", "Em", "Cm", "Gm"],
        "tracks": [
            {"name": "Drums", "type": "drums", "instruments": ["XO", "Ableton Drum Rack"]},
            {"name": "808 Bass", "type": "bass", "instruments": ["Serum", "Vital"]},
            {"name": "Synth Lead", "type": "synth", "instruments": ["Serum", "Omnisphere"]},
            {"name": "Pad/Atmosphere", "type": "synth", "instruments": ["Vital", "Omnisphere"]},
            {"name": "Vocal", "type": "vocal", "instruments": []},
            {"name": "FX", "type": "synth", "instruments": ["Serum"]},
        ],
        "master_chain": "master",
        "notes": "Dembow rhythm (kick-snare offbeat pattern), heavy 808 bass, "
                 "Latin percussion elements. Simple catchy melodies, vocal hooks.",
    },
}


# --- Genre-specific mixing overrides (from KB) ---

GENRE_MIXING_OVERRIDES: dict[str, dict[str, list[dict[str, Any]]]] = {
    "dark_rnb": {
        "vocal": [
            {"step": 4, "role": "compression",
             "plugins": ["Softube TLA-100A"],
             "settings": {"ratio": "2:1", "attack": "auto (opto)", "gain_reduction": "3-5dB"},
             "notes": "Opto for smooth Dark RnB warmth"},
            {"step": 8, "role": "reverb",
             "plugins": ["Valhalla VintageVerb"],
             "settings": {"decay": "2.5-3s", "mix": "20-30%", "mode": "dark plate"},
             "notes": "Heavy reverb for atmospheric depth"},
        ],
        "drums": [
            {"step": 3, "role": "saturation",
             "plugins": ["Soundtoys Decapitator"],
             "settings": {"drive": "low", "style": "tape", "mix": "15-25%"},
             "notes": "Subtle warmth for dark aesthetic"},
        ],
        "bass": [
            {"step": 3, "role": "saturation",
             "plugins": ["FabFilter Saturn 2"],
             "settings": {"drive": "medium", "band": "above 200Hz", "mix": "40%", "style": "warm tube"},
             "notes": "Detuned 808 harmonics for dark R&B weight"},
        ],
    },
    "trap": {
        "vocal": [
            {"step": 4, "role": "compression",
             "plugins": ["FabFilter Pro-C 2"],
             "settings": {"ratio": "4:1", "attack": "3-5ms", "style": "vocal"},
             "notes": "Fast, punchy for Trap energy"},
        ],
        "drums": [
            {"step": 2, "role": "compression",
             "plugins": ["FabFilter Pro-C 2"],
             "settings": {"ratio": "6:1", "attack": "1ms", "release": "fast", "style": "punch"},
             "notes": "Aggressive compression for hard-hitting trap drums"},
            {"step": 4, "role": "transient_shaping",
             "plugins": ["Neutron Transient Shaper"],
             "settings": {"attack": "+20%", "sustain": "-10%"},
             "notes": "Emphasize transients for trap punch"},
        ],
        "bass": [
            {"step": 3, "role": "saturation",
             "plugins": ["FabFilter Saturn 2"],
             "settings": {"band": "200Hz-2kHz", "drive": "high", "mix": "50%"},
             "notes": "Aggressive 808 harmonics for trap"},
        ],
    },
    "pop": {
        "vocal": [
            {"step": 1, "role": "pitch_correction",
             "plugins": ["Auto-Tune Pro"],
             "settings": {"retune_speed": "fast", "humanize": 30},
             "notes": "Tighter pitch for polished pop vocal"},
            {"step": 6, "role": "additive_eq",
             "plugins": ["FabFilter Pro-Q 3"],
             "settings": {"air": "12kHz +3dB shelf", "presence": "4kHz +2dB Q2"},
             "notes": "Extra brightness for pop clarity"},
        ],
    },
    "neo_soul": {
        "vocal": [
            {"step": 4, "role": "compression",
             "plugins": ["Softube TLA-100A"],
             "settings": {"ratio": "2:1", "gain_reduction": "2-4dB"},
             "notes": "Gentle opto compression for natural neo soul dynamics"},
            {"step": 5, "role": "saturation",
             "plugins": ["Soundtoys Decapitator"],
             "settings": {"drive": "very low", "style": "tube", "mix": "10-20%"},
             "notes": "Subtle warmth preserving organic feel"},
        ],
    },
    "drill": {
        "vocal": [
            {"step": 8, "role": "reverb",
             "plugins": ["FabFilter Pro-R"],
             "settings": {"decay": "0.8-1.2s", "pre_delay": "20ms", "mix": "10-15%"},
             "notes": "Tight reverb for drill clarity"},
        ],
        "drums": [
            {"step": 2, "role": "compression",
             "plugins": ["FabFilter Pro-C 2"],
             "settings": {"ratio": "6:1", "attack": "0.5ms", "release": "50ms", "style": "punch"},
             "notes": "Very fast attack for drill drum impact"},
        ],
        "bass": [
            {"step": 3, "role": "saturation",
             "plugins": ["FabFilter Saturn 2"],
             "settings": {"band": "above 200Hz", "drive": "high", "mix": "60%"},
             "notes": "Heavy distortion on 808 sustain for drill growl"},
        ],
    },
}


class GenreTemplates:
    """Provides mixing/mastering templates and genre session blueprints.

    Templates are designed around the user's available plugins and
    can be filtered by what's actually installed.
    """

    def get_mixing_template(
        self,
        track_type: str,
        available_plugins: list[str] | None = None,
        genre: str | None = None,
    ) -> list[dict[str, Any]]:
        """Get a mixing chain template for a given track type.

        Args:
            track_type: One of 'vocal', 'drums', 'bass', 'guitar', 'synth', 'master'.
            available_plugins: If provided, filters to only plugins the user has.
            genre: If provided, merges genre-specific overrides from GENRE_MIXING_OVERRIDES.

        Returns:
            Ordered list of chain steps with plugin suggestions and settings.
        """
        template = MIXING_TEMPLATES.get(track_type.lower())
        if template is None:
            logger.warning("Unknown track type: %s", track_type)
            return []

        # Deep copy to avoid mutating the base template
        result = copy.deepcopy(template)

        # Apply genre overrides
        if genre:
            result = _apply_genre_overrides(result, track_type.lower(), genre.lower())

        if available_plugins is not None:
            result = _filter_chain_by_available(result, available_plugins)

        return result

    def get_mastering_chain(
        self,
        target_lufs: float = -14.0,
        available_plugins: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        """Get a mastering chain template.

        Args:
            target_lufs: Target loudness in LUFS (default -14 for streaming).
            available_plugins: If provided, filters to only available plugins.

        Returns:
            Ordered mastering chain.
        """
        chain = MIXING_TEMPLATES.get("master", [])
        # Adjust limiter target LUFS
        result = []
        for step in chain:
            step_copy = {**step, "settings": {**step["settings"]}}
            if step_copy["role"] == "limiter":
                step_copy["settings"]["target_lufs"] = target_lufs
            result.append(step_copy)

        if available_plugins is not None:
            result = _filter_chain_by_available(result, available_plugins)

        return result

    def get_genre_template(self, genre: str) -> dict[str, Any] | None:
        """Get a full session template for a genre.

        Args:
            genre: Genre key (e.g. 'rnb_modern', 'trap', 'pop', 'lofi_hiphop').

        Returns:
            Genre template dict or None if not found.
        """
        return GENRE_TEMPLATES.get(genre.lower())

    def list_track_types(self) -> list[str]:
        """List all available track types for mixing templates."""
        return sorted(MIXING_TEMPLATES.keys())

    def list_genres(self) -> list[str]:
        """List all available genre templates."""
        return sorted(GENRE_TEMPLATES.keys())

    def get_full_session_plan(
        self,
        genre: str,
        available_plugins: list[str] | None = None,
    ) -> dict[str, Any] | None:
        """Get a complete session plan: genre template + mixing chains per track.

        Args:
            genre: Genre key.
            available_plugins: If provided, filters plugin suggestions.

        Returns:
            Dict with genre info, tracks with their mixing chains, and master chain.
        """
        genre_tmpl = self.get_genre_template(genre)
        if genre_tmpl is None:
            return None

        tracks_with_chains = []
        for track in genre_tmpl["tracks"]:
            track_type = track["type"]
            chain = self.get_mixing_template(track_type, available_plugins)
            tracks_with_chains.append({
                **track,
                "mixing_chain": chain,
            })

        master_chain = self.get_mastering_chain(
            target_lufs=-14.0, available_plugins=available_plugins
        )

        return {
            "genre": genre_tmpl["name"],
            "bpm_range": genre_tmpl["bpm_range"],
            "time_signature": genre_tmpl["time_signature"],
            "key_suggestions": genre_tmpl["key_suggestions"],
            "tracks": tracks_with_chains,
            "master_chain": master_chain,
            "notes": genre_tmpl["notes"],
        }


# --- Helpers ---


def _apply_genre_overrides(
    chain: list[dict[str, Any]],
    track_type: str,
    genre: str,
) -> list[dict[str, Any]]:
    """Merge genre-specific overrides into a base chain.

    Overrides replace steps by matching 'role'. If an override role exists
    in the base chain, it replaces that step's plugins/settings/notes.
    """
    overrides = GENRE_MIXING_OVERRIDES.get(genre, {}).get(track_type, [])
    if not overrides:
        return chain

    override_by_role: dict[str, dict[str, Any]] = {}
    for ov in overrides:
        override_by_role[ov["role"]] = ov

    result = []
    for step in chain:
        role = step["role"]
        if role in override_by_role:
            ov = override_by_role.pop(role)
            merged = {
                **step,
                "plugins": ov.get("plugins", step["plugins"]),
                "settings": {**step["settings"], **ov.get("settings", {})},
                "notes": ov.get("notes", step.get("notes", "")),
                "genre_override": genre,
            }
            result.append(merged)
        else:
            result.append(step)

    return result


def _filter_chain_by_available(
    chain: list[dict[str, Any]],
    available_plugins: list[str],
) -> list[dict[str, Any]]:
    """Filter chain steps to only include available plugins.

    Each step keeps only the plugins the user actually has.
    Steps with no matching plugins are kept but with empty plugin list.
    """
    available_lower = {p.lower() for p in available_plugins}
    result = []
    for step in chain:
        matching = [
            p for p in step["plugins"]
            if any(avail in p.lower() or p.lower() in avail for avail in available_lower)
        ]
        result.append({
            **step,
            "plugins": matching if matching else step["plugins"],
            "available": len(matching) > 0,
        })
    return result
