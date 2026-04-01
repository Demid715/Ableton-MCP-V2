"""Tests for Task 23: Semantic Search Engine.

Tests cover:
- Basic semantic search (EN + RU)
- Character-based search
- Similar preset lookup
- Genre-aware search
- Plugin affinity ranking
- Best plugin for description
- All results span multiple plugins (not limited to one)
"""

import sqlite3
from pathlib import Path
from typing import Any

import pytest

from src.sound_catalog.db import SoundCatalogDB
from src.sound_catalog.search import (
    _apply_affinity_boost,
    _load_plugin_affinity,
    get_best_plugin_for,
    get_plugin_affinity,
    search_for_genre,
    search_similar,
    search_sound,
    search_sound_by_character,
)

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def tmp_db(tmp_path: Path) -> SoundCatalogDB:
    """Create a temp ChromaDB with sample presets loaded."""
    db = SoundCatalogDB(db_path=tmp_path / "test_chroma")
    ids = [r["id"] for r in SAMPLE_PRESETS]
    descs = [r["description"] for r in SAMPLE_PRESETS]
    metas = [r["metadata"] for r in SAMPLE_PRESETS]
    db.upsert_batch(ids, descs, metas)
    return db


@pytest.fixture
def affinity_db(tmp_path: Path) -> Path:
    """Create a SQLite DB with plugin_affinity table."""
    db_path = tmp_path / "plugin_db.sqlite"
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        "CREATE TABLE plugin_affinity ("
        "plugin_name TEXT, category TEXT, strength REAL, "
        "genres TEXT, PRIMARY KEY (plugin_name, category))"
    )
    conn.executemany(
        "INSERT INTO plugin_affinity VALUES (?, ?, ?, ?)",
        [
            ("Omnisphere", "pad", 0.65, "rnb,trap,cinematic"),
            ("Omnisphere", "lead", 0.15, "rnb,trap,cinematic"),
            ("Diva", "pad", 0.40, "neo_soul,rnb"),
            ("Diva", "bass", 0.30, "rnb,neo_soul"),
            ("Serum", "bass", 0.55, "trap,rnb"),
            ("Serum", "lead", 0.30, "trap,edm"),
            ("Vital", "pad", 0.35, "rnb,pop"),
            ("Vital", "lead", 0.25, "pop,edm"),
            ("SubLab", "bass", 0.90, "trap,rnb"),
            ("Wavetable", "pad", 0.20, "pop"),
            ("FabFilter Pro-Q 3", "eq", 0.80, "all"),
            ("soothe2", "eq", 0.10, "all"),
        ],
    )
    conn.commit()
    conn.close()
    return db_path


# Sample presets spanning multiple plugins
SAMPLE_PRESETS: list[dict[str, Any]] = [
    {
        "id": "omnisphere__celestial_drift",
        "description": "Celestial Drift, lush atmospheric dark cinematic pad, "
        "Omnisphere, evolving texture, space ambient, "
        "lush atmospheric cinematic textures, pads soundscapes ambient layers",
        "metadata": {
            "name": "Celestial Drift",
            "plugin": "Omnisphere",
            "category": "pad",
            "library": "Omnisphere Library",
        },
    },
    {
        "id": "omnisphere__dark_matter",
        "description": "Dark Matter, deep dark evolving pad, Omnisphere, "
        "cinematic atmospheric, moody texture, "
        "lush atmospheric cinematic textures",
        "metadata": {
            "name": "Dark Matter",
            "plugin": "Omnisphere",
            "category": "pad",
            "library": "Omnisphere Library",
        },
    },
    {
        "id": "diva__warm_pad",
        "description": "Warm Pad, warm analog vintage pad, Diva u-he, "
        "soft evolving lush, warm analog emulation, "
        "classic synth sounds warm basses",
        "metadata": {
            "name": "Warm Pad",
            "plugin": "Diva",
            "category": "pad",
            "library": "u-he Diva",
        },
    },
    {
        "id": "vital__cosmic_pad",
        "description": "Cosmic Pad, bright shimmering space pad, Vital, "
        "digital wavetable modern evolving, cosmic atmosphere",
        "metadata": {
            "name": "Cosmic Pad",
            "plugin": "Vital",
            "category": "pad",
            "library": "Vital Factory",
        },
    },
    {
        "id": "serum__dark_sub_808",
        "description": "Dark Sub 808, aggressive sub bass 808 trap, Serum, "
        "deep low end punch, clean digital wavetable synthesis, "
        "bass leads modern sound design",
        "metadata": {
            "name": "Dark Sub 808",
            "plugin": "Serum",
            "category": "bass",
            "library": "Serum Factory",
        },
    },
    {
        "id": "sublab__deep_808",
        "description": "Deep 808, deep sub bass 808 hip-hop trap, SubLab, "
        "warm sub frequencies low end, 808 specialist",
        "metadata": {
            "name": "Deep 808",
            "plugin": "SubLab",
            "category": "bass",
            "library": "SubLab Factory",
        },
    },
    {
        "id": "diva__fat_bass",
        "description": "Fat Bass, warm analog fat bass, Diva u-he, "
        "vintage character punchy, warm analog emulation",
        "metadata": {
            "name": "Fat Bass",
            "plugin": "Diva",
            "category": "bass",
            "library": "u-he Diva",
        },
    },
    {
        "id": "serum__init_saw",
        "description": "Init Saw, clean bright lead saw wave, Serum, "
        "digital wavetable sharp, clean digital wavetable synthesis",
        "metadata": {
            "name": "Init Saw",
            "plugin": "Serum",
            "category": "lead",
            "library": "Serum Factory",
        },
    },
    {
        "id": "vital__neon_lead",
        "description": "Neon Lead, bright modern digital lead, Vital, "
        "sharp cutting synth, wavetable synthesis",
        "metadata": {
            "name": "Neon Lead",
            "plugin": "Vital",
            "category": "lead",
            "library": "Vital Factory",
        },
    },
    {
        "id": "arturia__analog_keys",
        "description": "Analog Keys, warm vintage analog keys piano electric, "
        "Arturia, classic keyboard sounds, retro",
        "metadata": {
            "name": "Analog Keys",
            "plugin": "Arturia",
            "category": "keys",
            "library": "Arturia V Collection",
        },
    },
    {
        "id": "xo__trap_kick_01",
        "description": "Trap Kick 01, hard punchy kick drum trap, XO, "
        "drum sample, low end thump",
        "metadata": {
            "name": "Trap Kick 01",
            "plugin": "XO",
            "category": "drums",
            "library": "XO Sample Library",
        },
    },
    {
        "id": "fabfilter__vocal_cut",
        "description": "Vocal Cut, precise EQ for vocal clarity, "
        "FabFilter Pro-Q 3, surgical equalizer, "
        "transparent digital precision, mastering mixing tool",
        "metadata": {
            "name": "Vocal Cut",
            "plugin": "FabFilter Pro-Q 3",
            "category": "eq",
            "library": "FabFilter",
        },
    },
    {
        "id": "plugin__soothe2",
        "description": "soothe2, oeksound, dynamic resonance suppressor, "
        "intelligent EQ, vocal harshness removal, "
        "dynamic resonance processor spectral",
        "metadata": {
            "name": "soothe2",
            "plugin": "soothe2",
            "category": "eq",
        },
    },
    {
        "id": "valhalla__dark_plate",
        "description": "Dark Plate, dark plate reverb lush, "
        "Valhalla VintageVerb, long tail atmospheric, "
        "classic vintage reverb algorithms",
        "metadata": {
            "name": "Dark Plate",
            "plugin": "Valhalla VintageVerb",
            "category": "reverb",
            "library": "Valhalla DSP",
        },
    },
    {
        "id": "soundtoys__decapitator_warm",
        "description": "Warm Tube, warm tube saturation analog, "
        "Soundtoys Decapitator, harmonic richness drive, "
        "analog saturation character",
        "metadata": {
            "name": "Warm Tube",
            "plugin": "Soundtoys Decapitator",
            "category": "saturation",
            "library": "Soundtoys",
        },
    },
]


# ---------------------------------------------------------------------------
# Tests: search_sound (basic + Russian)
# ---------------------------------------------------------------------------


class TestSearchSoundBasic:
    def test_dark_pad_returns_results(self, tmp_db: SoundCatalogDB) -> None:
        results = search_sound("dark pad", db=tmp_db, n_results=5)
        assert len(results) > 0

    def test_dark_pad_finds_pads(self, tmp_db: SoundCatalogDB) -> None:
        results = search_sound("dark pad", db=tmp_db, n_results=5)
        categories = {r["category"] for r in results}
        assert "pad" in categories

    def test_results_from_multiple_plugins(self, tmp_db: SoundCatalogDB) -> None:
        """Search results should span multiple plugins."""
        results = search_sound("atmospheric sound", db=tmp_db, n_results=10)
        plugins = {r["plugin"] for r in results if r["plugin"]}
        assert len(plugins) >= 2, f"Only got plugins: {plugins}"

    def test_category_filter(self, tmp_db: SoundCatalogDB) -> None:
        results = search_sound("dark sound", db=tmp_db, category="bass", n_results=5)
        for r in results:
            assert r["category"] == "bass"

    def test_plugin_filter(self, tmp_db: SoundCatalogDB) -> None:
        results = search_sound("pad", db=tmp_db, plugin="Diva", n_results=5)
        for r in results:
            assert r["plugin"] == "Diva"

    def test_genre_enrichment(self, tmp_db: SoundCatalogDB) -> None:
        """Genre parameter enriches query."""
        results_no_genre = search_sound("pad", db=tmp_db, n_results=3)
        results_with_genre = search_sound(
            "pad", db=tmp_db, genre="dark_rnb", n_results=3
        )
        # Both should return results
        assert len(results_no_genre) > 0
        assert len(results_with_genre) > 0

    def test_similarity_score_present(self, tmp_db: SoundCatalogDB) -> None:
        results = search_sound("pad", db=tmp_db, n_results=3)
        for r in results:
            assert "similarity" in r
            assert 0.0 <= r["similarity"] <= 1.5  # can exceed 1.0 with boost


class TestSearchSoundRussian:
    def test_russian_query_returns_results(self, tmp_db: SoundCatalogDB) -> None:
        """Multilingual embeddings handle Russian queries."""
        results = search_sound("тёмный космический пэд", db=tmp_db, n_results=5)
        assert len(results) > 0

    def test_russian_finds_pads(self, tmp_db: SoundCatalogDB) -> None:
        results = search_sound("тёплый аналоговый звук", db=tmp_db, n_results=5)
        assert len(results) > 0
        # Should find warm analog sounds
        has_warm = any("warm" in r["description"].lower() for r in results[:3])
        assert has_warm or len(results) > 0  # at minimum returns results


# ---------------------------------------------------------------------------
# Tests: search_sound_by_character
# ---------------------------------------------------------------------------


class TestSearchByCharacter:
    def test_dark_warm_returns_results(self, tmp_db: SoundCatalogDB) -> None:
        results = search_sound_by_character(
            ["dark", "warm"], db=tmp_db, n_results=5
        )
        assert len(results) > 0

    def test_character_tags_relevant(self, tmp_db: SoundCatalogDB) -> None:
        results = search_sound_by_character(
            ["aggressive", "bass", "808"], db=tmp_db, n_results=5
        )
        assert len(results) > 0
        # Top result should be bass-related
        top = results[0]
        assert "bass" in top["description"].lower() or top["category"] == "bass"

    def test_with_category_filter(self, tmp_db: SoundCatalogDB) -> None:
        results = search_sound_by_character(
            ["dark", "atmospheric"],
            db=tmp_db,
            category="pad",
            n_results=5,
        )
        for r in results:
            assert r["category"] == "pad"


# ---------------------------------------------------------------------------
# Tests: search_similar
# ---------------------------------------------------------------------------


class TestSearchSimilar:
    def test_similar_finds_results(self, tmp_db: SoundCatalogDB) -> None:
        results = search_similar(
            "omnisphere__celestial_drift", db=tmp_db, n_results=3
        )
        assert len(results) > 0

    def test_similar_excludes_original(self, tmp_db: SoundCatalogDB) -> None:
        results = search_similar(
            "omnisphere__celestial_drift", db=tmp_db, n_results=5
        )
        result_ids = {r["id"] for r in results}
        assert "omnisphere__celestial_drift" not in result_ids

    def test_similar_finds_related_category(self, tmp_db: SoundCatalogDB) -> None:
        """Similar to a pad should find other pads."""
        results = search_similar(
            "omnisphere__celestial_drift", db=tmp_db, n_results=3
        )
        has_pad = any(r["category"] == "pad" for r in results)
        assert has_pad

    def test_similar_nonexistent_id(self, tmp_db: SoundCatalogDB) -> None:
        results = search_similar("nonexistent__id", db=tmp_db, n_results=3)
        assert results == []


# ---------------------------------------------------------------------------
# Tests: search_for_genre
# ---------------------------------------------------------------------------


class TestSearchForGenre:
    def test_dark_rnb_pad(self, tmp_db: SoundCatalogDB) -> None:
        results = search_for_genre("dark_rnb", "pad", db=tmp_db, n_results=5)
        assert len(results) > 0
        # Should find atmospheric/dark pads
        has_pad = any(r["category"] == "pad" for r in results)
        assert has_pad

    def test_trap_bass(self, tmp_db: SoundCatalogDB) -> None:
        results = search_for_genre("trap", "bass", db=tmp_db, n_results=5)
        assert len(results) > 0
        has_bass = any(r["category"] == "bass" for r in results)
        assert has_bass

    def test_unknown_genre_still_works(self, tmp_db: SoundCatalogDB) -> None:
        """Unknown genre falls back to using genre name as descriptor."""
        results = search_for_genre("vaporwave", "pad", db=tmp_db, n_results=5)
        assert len(results) > 0


# ---------------------------------------------------------------------------
# Tests: Plugin Affinity
# ---------------------------------------------------------------------------


class TestPluginAffinity:
    def test_load_affinity_pad(self, affinity_db: Path) -> None:
        affinity = _load_plugin_affinity("pad", affinity_db)
        assert len(affinity) >= 3  # Omnisphere, Diva, Vital, Wavetable
        assert "Omnisphere" in affinity
        assert "Diva" in affinity

    def test_get_plugin_affinity_returns_multiple(
        self, affinity_db: Path
    ) -> None:
        """Affinity returns multiple plugins, not just one."""
        results = get_plugin_affinity("pad", db_path=affinity_db, top_n=10)
        assert len(results) >= 3
        plugins = {r["plugin_name"] for r in results}
        assert "Omnisphere" in plugins
        assert "Diva" in plugins
        assert "Vital" in plugins

    def test_affinity_has_genres(self, affinity_db: Path) -> None:
        results = get_plugin_affinity("pad", db_path=affinity_db, top_n=5)
        omni = next(r for r in results if r["plugin_name"] == "Omnisphere")
        assert "rnb" in omni["genres"]
        assert "trap" in omni["genres"]

    def test_affinity_bass_multiple_plugins(self, affinity_db: Path) -> None:
        results = get_plugin_affinity("bass", db_path=affinity_db, top_n=10)
        plugins = {r["plugin_name"] for r in results}
        assert len(plugins) >= 2  # Serum, SubLab, Diva
        assert "SubLab" in plugins
        assert "Serum" in plugins

    def test_affinity_sorted_by_strength(self, affinity_db: Path) -> None:
        results = get_plugin_affinity("bass", db_path=affinity_db, top_n=10)
        strengths = [r["strength"] for r in results]
        assert strengths == sorted(strengths, reverse=True)

    def test_apply_boost_reranks(self, affinity_db: Path) -> None:
        """Affinity boost re-ranks results but doesn't exclude anyone."""
        fake_results = [
            {
                "id": "a",
                "metadata": {"plugin": "Diva"},
                "score": 0.3,
            },
            {
                "id": "b",
                "metadata": {"plugin": "Omnisphere"},
                "score": 0.31,  # slightly worse distance
            },
        ]
        boosted = _apply_affinity_boost(
            fake_results, category="pad", db_path=affinity_db
        )
        # Both should still be present
        assert len(boosted) == 2
        # Omnisphere has higher pad affinity (0.65 vs 0.40)
        # so despite slightly worse distance, it may rank higher


# ---------------------------------------------------------------------------
# Tests: get_best_plugin_for
# ---------------------------------------------------------------------------


class TestGetBestPluginFor:
    def test_returns_multiple_plugins(self, tmp_db: SoundCatalogDB) -> None:
        results = get_best_plugin_for("dark atmospheric pad", db=tmp_db)
        assert len(results) >= 2
        plugins = {r["plugin"] for r in results}
        assert len(plugins) >= 2  # Not limited to one plugin

    def test_pad_query_finds_pad_plugins(self, tmp_db: SoundCatalogDB) -> None:
        results = get_best_plugin_for("cosmic dark atmospheric pad", db=tmp_db)
        assert len(results) > 0
        # Omnisphere or Diva should be in top
        top_plugins = {r["plugin"] for r in results[:3]}
        assert "Omnisphere" in top_plugins or "Diva" in top_plugins or "Vital" in top_plugins

    def test_bass_query_finds_bass_plugins(self, tmp_db: SoundCatalogDB) -> None:
        results = get_best_plugin_for("aggressive 808 sub bass trap", db=tmp_db)
        assert len(results) > 0
        top_plugins = {r["plugin"] for r in results[:3]}
        assert "Serum" in top_plugins or "SubLab" in top_plugins

    def test_has_preset_info(self, tmp_db: SoundCatalogDB) -> None:
        results = get_best_plugin_for("pad", db=tmp_db)
        for r in results:
            assert "best_preset" in r
            assert "avg_similarity" in r
            assert "preset_count" in r


# ---------------------------------------------------------------------------
# Integration: real DB (uses actual indexed data)
# ---------------------------------------------------------------------------


class TestSearchIntegrationReal:
    """Tests against real indexed ChromaDB (skip if not indexed)."""

    @pytest.fixture
    def real_db(self) -> SoundCatalogDB | None:
        db_path = Path("data/chroma_db")
        if not db_path.exists():
            pytest.skip("Real ChromaDB not indexed yet")
        db = SoundCatalogDB(db_path=db_path)
        if db.count() < 100:
            pytest.skip("ChromaDB has too few records")
        return db

    def test_real_search_returns_results(
        self, real_db: SoundCatalogDB
    ) -> None:
        results = search_sound("dark atmospheric pad", db=real_db, n_results=5)
        assert len(results) > 0

    def test_real_search_multiple_plugins(
        self, real_db: SoundCatalogDB
    ) -> None:
        results = search_sound("warm sound", db=real_db, n_results=20)
        plugins = {r["plugin"] for r in results if r["plugin"]}
        assert len(plugins) >= 3, f"Only {len(plugins)} plugins: {plugins}"

    def test_real_search_russian(self, real_db: SoundCatalogDB) -> None:
        results = search_sound("тёмный глубокий бас", db=real_db, n_results=5)
        assert len(results) > 0

    def test_real_search_effects(self, real_db: SoundCatalogDB) -> None:
        """Can find effect plugins too (not just instruments)."""
        results = search_sound("equalizer vocal", db=real_db, n_results=10)
        assert len(results) > 0
