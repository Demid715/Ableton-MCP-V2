"""Tests for Task 19: ChromaDB Setup & Collection."""

from pathlib import Path

import pytest

from src.sound_catalog.db import SoundCatalogDB


@pytest.fixture
def db(tmp_path: Path) -> SoundCatalogDB:
    """Fresh ChromaDB instance in temp directory."""
    return SoundCatalogDB(db_path=tmp_path / "chroma_test")


# ===========================================================================
# Init
# ===========================================================================


class TestInit:
    def test_chroma_init(self, db: SoundCatalogDB) -> None:
        """Collection is accessible after init."""
        assert db.collection is not None
        assert db.count() == 0

    def test_collection_name(self, db: SoundCatalogDB) -> None:
        """Collection has correct name."""
        assert db.collection.name == "sound-catalog"

    def test_persistent_path_created(self, tmp_path: Path) -> None:
        """DB directory created on disk."""
        db_path = tmp_path / "chroma_persist"
        SoundCatalogDB(db_path=db_path)
        assert db_path.exists()


# ===========================================================================
# Upsert
# ===========================================================================


class TestUpsert:
    def test_upsert_single(self, db: SoundCatalogDB) -> None:
        """Single upsert → count == 1."""
        db.upsert("serum__init_saw", "Bright saw bass synth", {"category": "bass", "plugin": "Serum"})
        assert db.count() == 1

    def test_upsert_overwrites(self, db: SoundCatalogDB) -> None:
        """Upserting same ID doesn't duplicate."""
        db.upsert("serum__init_saw", "Bright saw bass", {"category": "bass"})
        db.upsert("serum__init_saw", "Updated saw bass", {"category": "bass"})
        assert db.count() == 1

    def test_upsert_batch(self, db: SoundCatalogDB) -> None:
        """Batch upsert 100 records."""
        ids = [f"preset_{i}" for i in range(100)]
        descs = [f"Preset number {i} with unique sound" for i in range(100)]
        metas = [{"category": "synth", "index": i} for i in range(100)]
        db.upsert_batch(ids, descs, metas)
        assert db.count() == 100

    def test_upsert_batch_empty(self, db: SoundCatalogDB) -> None:
        """Empty batch is a no-op."""
        db.upsert_batch([], [], [])
        assert db.count() == 0

    def test_upsert_batch_large(self, db: SoundCatalogDB) -> None:
        """Batch > 500 records (tests chunking)."""
        n = 600
        ids = [f"preset_{i}" for i in range(n)]
        descs = [f"Sound preset {i}" for i in range(n)]
        db.upsert_batch(ids, descs)
        assert db.count() == n


# ===========================================================================
# Search
# ===========================================================================


class TestSearch:
    @pytest.fixture(autouse=True)
    def _seed_data(self, db: SoundCatalogDB) -> None:
        """Seed test data for search tests."""
        ids = [
            "omni__dark_pad", "omni__cosmic_pad",
            "serum__saw_bass", "serum__808_sub",
            "vital__pluck_lead", "keyscape__rhodes",
            "omni__strings", "serum__wobble",
        ]
        descs = [
            "Dark ambient atmospheric pad, lush wide stereo, slow evolving",
            "Cosmic space pad with shimmer and reverb tail, ethereal",
            "Aggressive detuned saw bass, heavy distortion, punchy sub",
            "Deep 808 sub bass with long sustain and pitch slide, warm",
            "Bright pluck lead synth, short attack, metallic character",
            "Warm Rhodes electric piano, vintage keys, smooth jazz",
            "Orchestral string ensemble, cinematic wide stereo, legato",
            "Dubstep wobble bass with LFO modulation, aggressive growl",
        ]
        metas = [
            {"category": "pad", "plugin": "Omnisphere", "genre": "dark_rnb"},
            {"category": "pad", "plugin": "Omnisphere", "genre": "ambient"},
            {"category": "bass", "plugin": "Serum", "genre": "trap"},
            {"category": "bass", "plugin": "Serum", "genre": "trap"},
            {"category": "lead", "plugin": "Vital", "genre": "pop"},
            {"category": "keys", "plugin": "Keyscape", "genre": "neo_soul"},
            {"category": "pad", "plugin": "Omnisphere", "genre": "cinematic"},
            {"category": "bass", "plugin": "Serum", "genre": "dubstep"},
        ]
        db.upsert_batch(ids, descs, metas)

    def test_search_by_text(self, db: SoundCatalogDB) -> None:
        """'dark ambient pad' returns results."""
        results = db.search("dark ambient pad", n_results=5)
        assert len(results) > 0
        assert all("id" in r and "score" in r for r in results)

    def test_search_top_result_relevant(self, db: SoundCatalogDB) -> None:
        """Top result for 'dark pad' should be a pad."""
        results = db.search("dark atmospheric pad", n_results=3)
        top = results[0]
        assert top["metadata"]["category"] == "pad"

    def test_search_with_filter(self, db: SoundCatalogDB) -> None:
        """category='pad' filter returns only pads."""
        results = db.search("sound", n_results=10, where={"category": "pad"})
        assert len(results) > 0
        assert all(r["metadata"]["category"] == "pad" for r in results)

    def test_search_with_plugin_filter(self, db: SoundCatalogDB) -> None:
        """plugin='Serum' filter returns only Serum presets."""
        results = db.search("bass", n_results=10, where={"plugin": "Serum"})
        assert len(results) > 0
        assert all(r["metadata"]["plugin"] == "Serum" for r in results)

    def test_search_multilingual(self, db: SoundCatalogDB) -> None:
        """Russian query returns relevant results."""
        results = db.search("тёмный космический пэд", n_results=3)
        assert len(results) > 0
        # Top results should be pads (dark/cosmic)
        categories = [r["metadata"]["category"] for r in results[:2]]
        assert "pad" in categories

    def test_search_returns_score(self, db: SoundCatalogDB) -> None:
        """Results have numeric scores."""
        results = db.search("bass", n_results=3)
        for r in results:
            assert isinstance(r["score"], float)
            assert r["score"] >= 0.0

    def test_search_empty_collection(self, tmp_path: Path) -> None:
        """Search on empty collection returns empty list."""
        empty_db = SoundCatalogDB(db_path=tmp_path / "empty_chroma")
        results = empty_db.search("anything")
        assert results == []

    def test_search_bass_query(self, db: SoundCatalogDB) -> None:
        """'aggressive bass' should return bass presets at top."""
        results = db.search("aggressive heavy bass", n_results=3)
        assert results[0]["metadata"]["category"] == "bass"


# ===========================================================================
# Delete
# ===========================================================================


class TestDelete:
    def test_delete_single(self, db: SoundCatalogDB) -> None:
        """Delete removes record."""
        db.upsert("test__one", "Test sound", {"category": "test"})
        assert db.count() == 1
        db.delete("test__one")
        assert db.count() == 0

    def test_reset(self, db: SoundCatalogDB) -> None:
        """Reset clears all data."""
        db.upsert("a", "sound a", {"category": "test"})
        db.upsert("b", "sound b", {"category": "test"})
        assert db.count() == 2
        db.reset()
        assert db.count() == 0
