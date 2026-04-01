"""Tests for Sound Selection Strategy (Task 27)."""

from unittest.mock import patch

from src.orchestrator.sound_selector import (
    _get_native_fallback,
    _rank_candidates,
    select_sound,
    select_sounds_for_tracks,
)

# ---------------------------------------------------------------------------
# Mock catalog data — diverse plugins
# ---------------------------------------------------------------------------

MOCK_CATALOG = [
    {"id": "serum__fat_bass", "name": "Fat Bass", "plugin": "Serum", "score": 0.92},
    {"id": "vital__sub_bass", "name": "Sub Bass", "plugin": "Vital", "score": 0.88},
    {"id": "omnisphere__dark_pad", "name": "Dark Pad", "plugin": "Omnisphere", "score": 0.90},
    {"id": "diva__warm_lead", "name": "Warm Lead", "plugin": "Diva", "score": 0.85},
    {"id": "massive__growl", "name": "Growl Bass", "plugin": "Massive", "score": 0.83},
    {"id": "keyscape__rhodes", "name": "Classic Rhodes", "plugin": "Keyscape", "score": 0.91},
    {"id": "pigments__evolve", "name": "Evolving Pad", "plugin": "Pigments", "score": 0.87},
    {"id": "hive__lead", "name": "Hive Lead", "plugin": "Hive", "score": 0.80},
    {"id": "sylenth1__pluck", "name": "Bright Pluck", "plugin": "Sylenth1", "score": 0.82},
    {"id": "spire__trance", "name": "Trance Lead", "plugin": "Spire", "score": 0.79},
]


def _mock_search_for_genre(genre, role=None, n_results=10, **kwargs):
    """Return diverse presets filtered by role."""
    if role == "bass":
        return [c for c in MOCK_CATALOG if "bass" in c["name"].lower()][:n_results]
    if role == "drums":
        return []  # force fallback
    return MOCK_CATALOG[:n_results]


def _mock_search_sound(query, category="", genre="", n_results=10, **kwargs):
    return MOCK_CATALOG[:n_results]


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestSoundSelectionDiverse:
    """10 requests must return >= 5 different plugins."""

    @patch("src.sound_catalog.search.search_for_genre", side_effect=_mock_search_for_genre)
    @patch("src.sound_catalog.search.search_sound", side_effect=_mock_search_sound)
    def test_sound_selection_diverse(self, _mock_ss, _mock_sfg):
        track_specs = [
            {"name": f"Track {i}", "track_type": t}
            for i, t in enumerate([
                "bass", "synth", "lead", "pad", "keys",
                "bass", "synth", "lead", "pad", "keys",
            ])
        ]
        results = select_sounds_for_tracks(track_specs, genre="dark_rnb")
        plugins = {r["plugin"] for r in results if r["plugin"]}
        assert len(plugins) >= 5, f"Expected >= 5 different plugins, got {plugins}"


class TestSoundSelectionContextAware:
    """No duplicate plugins on adjacent tracks."""

    @patch("src.sound_catalog.search.search_for_genre", side_effect=_mock_search_for_genre)
    @patch("src.sound_catalog.search.search_sound", side_effect=_mock_search_sound)
    def test_sound_selection_context_aware(self, _mock_ss, _mock_sfg):
        track_specs = [
            {"name": "Bass", "track_type": "bass"},
            {"name": "Sub Bass", "track_type": "bass"},
        ]
        results = select_sounds_for_tracks(track_specs, genre="dark_rnb")
        # The two bass tracks should use different plugins
        if results[0]["plugin"] and results[1]["plugin"]:
            assert results[0]["plugin"] != results[1]["plugin"], (
                f"Both bass tracks use {results[0]['plugin']}"
            )


class TestSoundSelectionFallbackNative:
    """If catalog returns nothing, fall back to native Ableton."""

    @patch("src.sound_catalog.search.search_for_genre", return_value=[])
    @patch("src.sound_catalog.search.search_sound", return_value=[])
    def test_sound_selection_fallback_native(self, _mock_ss, _mock_sfg):
        result = select_sound("bass", genre="dark_rnb")
        assert result["source"] == "native_fallback"
        assert result["plugin"] in ["Analog", "Operator", "Wavetable"]

    def test_native_fallback_avoids_used(self):
        fb = _get_native_fallback("bass", context_plugins=["Analog"])
        assert fb != "Analog"
        assert fb in ["Operator", "Wavetable"]

    def test_native_fallback_all_used(self):
        """If all native fallbacks used, return first anyway."""
        fb = _get_native_fallback("bass", context_plugins=["Analog", "Operator", "Wavetable"])
        assert fb == "Analog"


class TestSoundSelectionUsesAllCatalog:
    """Search should go through full catalog, not limited subset."""

    @patch("src.sound_catalog.search.search_for_genre", side_effect=_mock_search_for_genre)
    @patch("src.sound_catalog.search.search_sound", side_effect=_mock_search_sound)
    def test_sound_selection_uses_all_catalog(self, _mock_ss, _mock_sfg):
        result = select_sound("synth", genre="dark_rnb", n_candidates=20)
        assert result["source"] == "catalog"
        # search_for_genre was called (which searches full catalog)
        _mock_sfg.assert_called_once()


class TestSoundSelectionAffinity:
    """Plugin affinity boost must be applied but not exclude others."""

    def test_sound_selection_affinity_ranking(self):
        candidates = [
            {"id": "a", "name": "A", "plugin": "Serum", "score": 0.80},
            {"id": "b", "name": "B", "plugin": "Vital", "score": 0.82},
        ]
        ranked = _rank_candidates(candidates, context_plugins=[], prefer_plugin="Serum")
        # Serum gets +0.10 boost: 0.80+0.10=0.90 > 0.82
        assert ranked[0]["plugin"] == "Serum"

    def test_diversity_penalty_works(self):
        candidates = [
            {"id": "a", "name": "A", "plugin": "Serum", "score": 0.90},
            {"id": "b", "name": "B", "plugin": "Vital", "score": 0.85},
        ]
        ranked = _rank_candidates(candidates, context_plugins=["Serum"], prefer_plugin="")
        # Serum: 0.90 - 0.15 = 0.75 < 0.85
        assert ranked[0]["plugin"] == "Vital"

    def test_multiple_occurrences_penalty(self):
        candidates = [
            {"id": "a", "name": "A", "plugin": "Serum", "score": 0.95},
            {"id": "b", "name": "B", "plugin": "Vital", "score": 0.70},
        ]
        ranked = _rank_candidates(
            candidates, context_plugins=["Serum", "Serum"], prefer_plugin="",
        )
        # Serum: 0.95 - 0.15 - 0.10 = 0.70 <= 0.70
        assert ranked[0]["plugin"] == "Vital" or ranked[0]["_score"] <= 0.70
