"""Sound Selection Strategy — smart instrument/preset selection for tracks.

Selects presets from 66K+ Sound Catalog entries with:
- Diversity: avoids repeating the same plugin across tracks
- Context awareness: considers what's already on other tracks
- Plugin affinity: uses genre-specific plugin ranking
- Fallback: Ableton native instruments when VST unavailable
"""

from __future__ import annotations

from typing import Any

from src.shared.logger import get_logger

logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# Native Ableton instrument fallbacks
# ---------------------------------------------------------------------------

NATIVE_FALLBACKS: dict[str, list[str]] = {
    "bass": ["Analog", "Operator", "Wavetable"],
    "drums": ["Drum Rack", "Impulse"],
    "synth": ["Wavetable", "Operator", "Analog"],
    "pad": ["Wavetable", "Operator"],
    "lead": ["Wavetable", "Analog", "Operator"],
    "keys": ["Electric", "Collision", "Operator"],
    "arp": ["Wavetable", "Analog"],
    "fx": ["Wavetable", "Operator"],
    "pluck": ["Collision", "Tension", "Wavetable"],
    "strings": ["Tension", "Operator"],
    "guitar": ["Collision", "Tension"],
}


def select_sound(
    track_type: str,
    genre: str = "",
    context_plugins: list[str] | None = None,
    prefer_plugin: str = "",
    n_candidates: int = 20,
) -> dict[str, Any]:
    """Select best preset for a track, considering diversity and affinity.

    Args:
        track_type: Track type (bass, drums, synth, pad, lead, keys, etc.).
        genre: Genre name for affinity boost.
        context_plugins: Plugins already used on other tracks (avoid duplicates).
        prefer_plugin: If set, prefer this plugin.
        n_candidates: Number of candidates to fetch from catalog.

    Returns:
        Dict with plugin, preset_id, preset_name, source ("catalog" or "native_fallback").
    """
    context_plugins = context_plugins or []

    # 1. Try Sound Catalog search
    candidates = _search_catalog(track_type, genre, n_candidates)

    # 2. Score and rank candidates
    ranked = _rank_candidates(candidates, context_plugins, prefer_plugin)

    # 3. Pick best
    if ranked:
        best = ranked[0]
        return {
            "plugin": best.get("plugin", ""),
            "preset_id": best.get("id", ""),
            "preset_name": best.get("name", ""),
            "score": best.get("_score", 0.0),
            "source": "catalog",
        }

    # 4. Fallback to native Ableton instruments
    fallback = _get_native_fallback(track_type, context_plugins)
    return {
        "plugin": fallback,
        "preset_id": "",
        "preset_name": "",
        "score": 0.0,
        "source": "native_fallback",
    }


def select_sounds_for_tracks(
    track_specs: list[dict[str, str]],
    genre: str = "",
) -> list[dict[str, Any]]:
    """Select sounds for multiple tracks, ensuring diversity.

    Args:
        track_specs: List of {"name": ..., "track_type": ..., "prefer_plugin": ...}.
        genre: Genre name.

    Returns:
        List of selection dicts (one per track).
    """
    results: list[dict[str, Any]] = []
    used_plugins: list[str] = []

    for spec in track_specs:
        track_type = spec.get("track_type", "synth")
        prefer = spec.get("prefer_plugin", "")

        selection = select_sound(
            track_type=track_type,
            genre=genre,
            context_plugins=used_plugins,
            prefer_plugin=prefer,
        )

        results.append({
            "track_name": spec.get("name", ""),
            **selection,
        })

        # Track used plugins for diversity
        plugin = selection.get("plugin", "")
        if plugin:
            used_plugins.append(plugin)

    return results


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _search_catalog(
    track_type: str,
    genre: str,
    n_results: int,
) -> list[dict[str, Any]]:
    """Search Sound Catalog for candidates."""
    try:
        if genre:
            from src.sound_catalog.search import search_for_genre

            results = search_for_genre(
                genre,
                role=track_type,
                n_results=n_results,
            )
            if results:
                return results

        # Fallback: text search by track type
        from src.sound_catalog.search import search_sound

        return search_sound(
            query=track_type,
            category=track_type if track_type in (
                "bass", "pad", "lead", "keys", "drums", "arp", "fx",
            ) else "",
            genre=genre or "",
            n_results=n_results,
        )
    except Exception as e:
        logger.debug("Catalog search failed: %s", e)
        return []


def _rank_candidates(
    candidates: list[dict[str, Any]],
    context_plugins: list[str],
    prefer_plugin: str,
) -> list[dict[str, Any]]:
    """Rank candidates by score with diversity penalty and preference boost.

    Scoring:
    - Base: semantic similarity score from catalog (0.0–1.0)
    - Penalty: -0.15 if plugin already used on another track
    - Extra penalty: -0.10 for each additional occurrence of same plugin
    - Boost: +0.10 if matches prefer_plugin
    """
    scored: list[dict[str, Any]] = []

    for c in candidates:
        base_score = c.get("score", 0.5)
        plugin = c.get("plugin", "")

        # Diversity penalty
        occurrences = context_plugins.count(plugin)
        diversity_penalty = 0.0
        if occurrences > 0:
            diversity_penalty = 0.15 + 0.10 * (occurrences - 1)

        # Preference boost
        pref_boost = 0.10 if prefer_plugin and plugin.lower() == prefer_plugin.lower() else 0.0

        final_score = base_score - diversity_penalty + pref_boost
        c["_score"] = final_score
        scored.append(c)

    scored.sort(key=lambda x: x["_score"], reverse=True)
    return scored


def _get_native_fallback(
    track_type: str,
    context_plugins: list[str],
) -> str:
    """Get native Ableton instrument as fallback, avoiding used plugins."""
    fallbacks = NATIVE_FALLBACKS.get(track_type, ["Wavetable"])

    for fb in fallbacks:
        if fb not in context_plugins:
            return fb

    # All fallbacks used — return first anyway
    return fallbacks[0]
