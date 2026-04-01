"""Arrangement Structure Templates — song form blueprints.

Templates define section layout (bars, energy, active tracks, automation hints)
for different song forms and genres.

Templates:
- standard: Intro → Verse → Chorus → Bridge → Verse → Chorus → Outro (IVCBVCO)
- extended: Adds pre-chorus, breakdown, double chorus
- minimal: Short form for sketches (Intro → Loop → Build → Drop → Outro)
- experimental: Non-standard form with ambient sections
"""

from __future__ import annotations

from typing import Any

# ---------------------------------------------------------------------------
# Section dataclass-like dicts
# ---------------------------------------------------------------------------


def _section(
    name: str,
    bars: int,
    energy: float,
    active_tracks: list[str] | None = None,
    automation_hints: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Create a section dict."""
    return {
        "name": name,
        "bars": bars,
        "energy": energy,
        "active_tracks": active_tracks or ["all"],
        "automation_hints": automation_hints or {},
    }


# ---------------------------------------------------------------------------
# Templates
# ---------------------------------------------------------------------------

ARRANGEMENT_TEMPLATES: dict[str, dict[str, Any]] = {
    "standard": {
        "name": "Standard (IVCBVCO)",
        "description": "Classic pop/R&B song form",
        "sections": [
            _section("Intro", 8, 0.3,
                     active_tracks=["pad", "fx"],
                     automation_hints={"filter": "sweep_up", "volume": "fade_in"}),
            _section("Verse 1", 16, 0.5,
                     active_tracks=["drums", "bass", "pad", "keys"]),
            _section("Chorus 1", 8, 0.8,
                     active_tracks=["all"],
                     automation_hints={"volume": "full"}),
            _section("Bridge", 8, 0.4,
                     active_tracks=["pad", "keys", "fx"],
                     automation_hints={"filter": "low_pass"}),
            _section("Verse 2", 16, 0.6,
                     active_tracks=["drums", "bass", "pad", "keys", "lead"]),
            _section("Chorus 2", 8, 0.9,
                     active_tracks=["all"],
                     automation_hints={"volume": "full", "energy": "peak"}),
            _section("Outro", 8, 0.2,
                     active_tracks=["pad", "fx"],
                     automation_hints={"volume": "fade_out", "filter": "sweep_down"}),
        ],
        "total_bars": 72,
    },
    "extended": {
        "name": "Extended (with Pre-Chorus & Breakdown)",
        "description": "Full production form with breakdowns",
        "sections": [
            _section("Intro", 8, 0.2,
                     active_tracks=["pad", "fx"],
                     automation_hints={"filter": "sweep_up", "volume": "fade_in"}),
            _section("Verse 1", 16, 0.5,
                     active_tracks=["drums", "bass", "pad", "keys"]),
            _section("Pre-Chorus", 4, 0.65,
                     active_tracks=["drums", "bass", "pad", "lead"],
                     automation_hints={"energy": "build", "filter": "sweep_up"}),
            _section("Chorus 1", 8, 0.85,
                     active_tracks=["all"],
                     automation_hints={"volume": "full"}),
            _section("Verse 2", 16, 0.55,
                     active_tracks=["drums", "bass", "pad", "keys", "lead"]),
            _section("Pre-Chorus 2", 4, 0.7,
                     active_tracks=["drums", "bass", "pad", "lead"],
                     automation_hints={"energy": "build"}),
            _section("Chorus 2", 8, 0.9,
                     active_tracks=["all"],
                     automation_hints={"volume": "full", "energy": "peak"}),
            _section("Breakdown", 8, 0.3,
                     active_tracks=["pad", "fx", "keys"],
                     automation_hints={"filter": "low_pass", "volume": "drop"}),
            _section("Final Chorus", 8, 1.0,
                     active_tracks=["all"],
                     automation_hints={"volume": "full", "energy": "maximum"}),
            _section("Outro", 8, 0.2,
                     active_tracks=["pad", "fx"],
                     automation_hints={"volume": "fade_out"}),
        ],
        "total_bars": 88,
    },
    "minimal": {
        "name": "Minimal (Sketch/Loop)",
        "description": "Short loop-based form for quick sketches",
        "sections": [
            _section("Intro", 4, 0.2,
                     active_tracks=["pad"],
                     automation_hints={"volume": "fade_in"}),
            _section("Loop A", 8, 0.6,
                     active_tracks=["drums", "bass", "pad"]),
            _section("Build", 4, 0.75,
                     active_tracks=["drums", "bass", "pad", "lead"],
                     automation_hints={"filter": "sweep_up", "energy": "build"}),
            _section("Drop", 8, 0.95,
                     active_tracks=["all"],
                     automation_hints={"volume": "full", "energy": "peak"}),
            _section("Outro", 4, 0.2,
                     active_tracks=["pad"],
                     automation_hints={"volume": "fade_out"}),
        ],
        "total_bars": 28,
    },
    "experimental": {
        "name": "Experimental (Non-linear)",
        "description": "Ambient/experimental form with unconventional structure",
        "sections": [
            _section("Atmosphere", 12, 0.15,
                     active_tracks=["pad", "fx"],
                     automation_hints={"filter": "evolving", "volume": "slow_fade_in"}),
            _section("Texture A", 8, 0.4,
                     active_tracks=["pad", "fx", "lead"],
                     automation_hints={"filter": "modulate"}),
            _section("Pulse", 8, 0.6,
                     active_tracks=["drums", "bass", "pad"],
                     automation_hints={"energy": "gradual_build"}),
            _section("Climax", 8, 0.9,
                     active_tracks=["all"],
                     automation_hints={"volume": "full", "energy": "peak"}),
            _section("Dissolve", 8, 0.3,
                     active_tracks=["pad", "fx"],
                     automation_hints={"filter": "sweep_down", "volume": "gradual_fade"}),
            _section("Silence", 4, 0.05,
                     active_tracks=["fx"],
                     automation_hints={"volume": "near_silent"}),
        ],
        "total_bars": 48,
    },
}

# ---------------------------------------------------------------------------
# Genre-specific template overrides
# ---------------------------------------------------------------------------

GENRE_TEMPLATE_MAP: dict[str, str] = {
    # Genres that use standard form
    "dark_rnb": "standard",
    "rnb_modern": "standard",
    "pop": "standard",
    "neo_soul": "standard",
    "afrobeats": "standard",
    "reggaeton": "standard",
    # Genres that benefit from extended form
    "trap": "extended",
    "drill": "extended",
    # Short/loop forms
    "lofi_hiphop": "minimal",
    # Non-standard
    "ambient": "experimental",
    "house": "extended",
}

# Genre-specific section adjustments
GENRE_SECTION_OVERRIDES: dict[str, dict[str, dict[str, Any]]] = {
    "trap": {
        "Intro": {"bars": 4, "energy": 0.2},
        "Chorus 1": {"bars": 8, "energy": 0.95},
        "Breakdown": {"bars": 4},
    },
    "drill": {
        "Intro": {"bars": 4, "energy": 0.3},
        "Verse 1": {"bars": 8},
        "Verse 2": {"bars": 8},
    },
    "dark_rnb": {
        "Intro": {"bars": 8, "energy": 0.2,
                  "automation_hints": {"filter": "dark_sweep_up", "volume": "slow_fade_in"}},
        "Bridge": {"bars": 8, "energy": 0.35,
                   "automation_hints": {"filter": "low_pass", "reverb": "wash"}},
    },
    "lofi_hiphop": {
        "Loop A": {"bars": 16},
        "Drop": {"bars": 16, "energy": 0.7},
    },
}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def get_arrangement_template(
    template_name: str = "standard",
    genre: str = "",
) -> dict[str, Any]:
    """Get an arrangement template, optionally adjusted for genre.

    Args:
        template_name: Template name (standard, extended, minimal, experimental).
            If empty, auto-select based on genre.
        genre: Optional genre for overrides.

    Returns:
        Template dict with sections, each having name/bars/energy/active_tracks/automation_hints.
    """
    # Auto-select template if genre provided and no explicit template
    if not template_name and genre:
        template_name = GENRE_TEMPLATE_MAP.get(genre.lower(), "standard")
    elif not template_name:
        template_name = "standard"

    template = ARRANGEMENT_TEMPLATES.get(template_name)
    if not template:
        template = ARRANGEMENT_TEMPLATES["standard"]

    # Deep copy sections to avoid mutating originals
    result = {
        "name": template["name"],
        "description": template["description"],
        "total_bars": template["total_bars"],
        "sections": [dict(s) for s in template["sections"]],
    }

    # Apply genre-specific overrides
    if genre and genre.lower() in GENRE_SECTION_OVERRIDES:
        overrides = GENRE_SECTION_OVERRIDES[genre.lower()]
        total = 0
        for section in result["sections"]:
            if section["name"] in overrides:
                section.update(overrides[section["name"]])
            total += section["bars"]
        result["total_bars"] = total

    return result


def list_templates() -> list[dict[str, str]]:
    """List available arrangement templates."""
    return [
        {"name": key, "description": t["description"], "total_bars": str(t["total_bars"])}
        for key, t in ARRANGEMENT_TEMPLATES.items()
    ]


def get_genre_template(genre: str) -> dict[str, Any]:
    """Convenience: auto-select best template for a genre.

    Args:
        genre: Genre name.

    Returns:
        Template dict with genre-specific adjustments.
    """
    template_name = GENRE_TEMPLATE_MAP.get(genre.lower(), "standard")
    return get_arrangement_template(template_name, genre)
