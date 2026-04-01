"""Tests for Task 22: Preset Indexer (batch upload to ChromaDB).

Tests cover:
- Full indexing pipeline
- Batch efficiency
- Deduplication on re-index
- index_stats correctness
- KB enrichment of descriptions
- Plugin affinity table
"""

import sqlite3
import time
from pathlib import Path
from typing import Any

import pytest

from src.sound_catalog.db import SoundCatalogDB
from src.sound_catalog.indexer import (
    _build_plugin_affinity,
    _collect_all_presets,
    _enrich_description,
    _load_kb_enrichment,
    index_stats,
)
from src.sound_catalog.preset_record import PresetRecord

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def tmp_db(tmp_path: Path) -> SoundCatalogDB:
    """Create a temp ChromaDB instance."""
    return SoundCatalogDB(db_path=tmp_path / "test_chroma")


@pytest.fixture
def sample_records() -> list[PresetRecord]:
    """Create sample preset records for testing."""
    return [
        PresetRecord(
            id="omnisphere__celestial_drift",
            name="Celestial Drift",
            plugin="Omnisphere",
            category="pad",
            subcategory="2.6",
            library="Omnisphere Library",
            description="Celestial Drift, pad, Omnisphere, Omnisphere Library",
        ),
        PresetRecord(
            id="serum__init_saw",
            name="Init Saw",
            plugin="Serum",
            category="lead",
            library="Factory",
            description="Init Saw, lead, Serum, Factory",
        ),
        PresetRecord(
            id="proq3__vocal_cut",
            name="Vocal Cut",
            plugin="FabFilter Pro-Q 3",
            category="eq",
            library="FabFilter",
            description="Vocal Cut, eq, FabFilter Pro-Q 3",
        ),
        PresetRecord(
            id="omnisphere__dark_matter",
            name="Dark Matter",
            plugin="Omnisphere",
            category="pad",
            library="Omnisphere Library",
            description="Dark Matter, pad, Omnisphere, Omnisphere Library",
        ),
        PresetRecord(
            id="diva__fat_bass",
            name="Fat Bass",
            plugin="Diva",
            category="bass",
            library="u-he Diva",
            description="Fat Bass, bass, Diva, u-he",
        ),
    ]


@pytest.fixture
def mock_kb_data() -> dict[str, dict[str, Any]]:
    """Mock KB enrichment data."""
    return {
        "omnisphere": {
            "name": "Omnisphere",
            "sound_character": "lush atmospheric cinematic textures",
            "best_use": "pads, soundscapes, ambient layers",
            "genre_tricks": {"rnb": "dark pads", "trap": "atmospheric layers"},
        },
        "serum": {
            "name": "Serum",
            "sound_character": "clean digital wavetable synthesis",
            "best_use": "bass, leads, modern sound design",
            "genre_tricks": {"trap": "808 bass", "rnb": "plucks"},
        },
        "diva": {
            "name": "Diva",
            "sound_character": "warm analog emulation",
            "best_use": "classic synth sounds, warm basses",
            "genre_tricks": {"neo_soul": "vintage pads"},
        },
    }


# ---------------------------------------------------------------------------
# Unit: _enrich_description
# ---------------------------------------------------------------------------


class TestEnrichDescription:
    def test_adds_sound_character(
        self, sample_records: list[PresetRecord], mock_kb_data: dict
    ) -> None:
        r = sample_records[0]  # Omnisphere
        enriched = _enrich_description(r, mock_kb_data)
        assert "lush atmospheric cinematic textures" in enriched

    def test_adds_best_use(
        self, sample_records: list[PresetRecord], mock_kb_data: dict
    ) -> None:
        r = sample_records[0]  # Omnisphere
        enriched = _enrich_description(r, mock_kb_data)
        assert "pads, soundscapes" in enriched

    def test_no_kb_returns_original(
        self, sample_records: list[PresetRecord]
    ) -> None:
        r = sample_records[2]  # FabFilter Pro-Q 3 — not in mock KB
        enriched = _enrich_description(r, {})
        assert enriched == r.description

    def test_partial_match(
        self, sample_records: list[PresetRecord], mock_kb_data: dict
    ) -> None:
        """Plugin name partial match works (e.g. 'Diva' in KB)."""
        r = sample_records[4]  # Diva
        enriched = _enrich_description(r, mock_kb_data)
        assert "warm analog emulation" in enriched


# ---------------------------------------------------------------------------
# Unit: _build_plugin_affinity
# ---------------------------------------------------------------------------


class TestBuildPluginAffinity:
    def test_creates_table(
        self,
        tmp_path: Path,
        sample_records: list[PresetRecord],
        mock_kb_data: dict,
    ) -> None:
        db_path = tmp_path / "test.sqlite"
        conn = sqlite3.connect(str(db_path))
        conn.execute(
            "CREATE TABLE plugins (name TEXT, vendor TEXT, category TEXT, subcategory TEXT)"
        )
        conn.commit()
        conn.close()

        _build_plugin_affinity(sample_records, mock_kb_data, db_path)

        conn = sqlite3.connect(str(db_path))
        rows = conn.execute("SELECT * FROM plugin_affinity").fetchall()
        conn.close()
        assert len(rows) > 0

    def test_strength_sums_to_one(
        self,
        tmp_path: Path,
        sample_records: list[PresetRecord],
        mock_kb_data: dict,
    ) -> None:
        db_path = tmp_path / "test.sqlite"
        conn = sqlite3.connect(str(db_path))
        conn.execute("CREATE TABLE IF NOT EXISTS plugins (name TEXT)")
        conn.commit()
        conn.close()

        _build_plugin_affinity(sample_records, mock_kb_data, db_path)

        conn = sqlite3.connect(str(db_path))
        plugins = conn.execute(
            "SELECT plugin_name, SUM(strength) FROM plugin_affinity GROUP BY plugin_name"
        ).fetchall()
        conn.close()
        for plugin, total_strength in plugins:
            assert abs(total_strength - 1.0) < 0.01, f"{plugin} strength sum = {total_strength}"

    def test_genres_from_kb(
        self,
        tmp_path: Path,
        sample_records: list[PresetRecord],
        mock_kb_data: dict,
    ) -> None:
        db_path = tmp_path / "test.sqlite"
        conn = sqlite3.connect(str(db_path))
        conn.execute("CREATE TABLE IF NOT EXISTS plugins (name TEXT)")
        conn.commit()
        conn.close()

        _build_plugin_affinity(sample_records, mock_kb_data, db_path)

        conn = sqlite3.connect(str(db_path))
        row = conn.execute(
            "SELECT genres FROM plugin_affinity WHERE plugin_name='Omnisphere' LIMIT 1"
        ).fetchone()
        conn.close()
        assert row is not None
        assert "rnb" in row[0]
        assert "trap" in row[0]


# ---------------------------------------------------------------------------
# Integration: index + search
# ---------------------------------------------------------------------------


class TestIndexPresetsIntegration:
    def test_index_sample_records(
        self, tmp_db: SoundCatalogDB, sample_records: list[PresetRecord]
    ) -> None:
        """Index sample records and verify count."""
        ids = [r.id for r in sample_records]
        descs = [r.description for r in sample_records]
        metas = [r.to_metadata() for r in sample_records]
        tmp_db.upsert_batch(ids, descs, metas)
        assert tmp_db.count() == 5

    def test_search_after_index(
        self, tmp_db: SoundCatalogDB, sample_records: list[PresetRecord]
    ) -> None:
        """Search returns relevant results after indexing."""
        ids = [r.id for r in sample_records]
        descs = [r.description for r in sample_records]
        metas = [r.to_metadata() for r in sample_records]
        tmp_db.upsert_batch(ids, descs, metas)

        results = tmp_db.search("dark atmospheric pad", n_results=3)
        assert len(results) > 0
        # Omnisphere pads should be in results
        result_ids = {r["id"] for r in results}
        assert "omnisphere__celestial_drift" in result_ids or "omnisphere__dark_matter" in result_ids

    def test_dedup_on_reindex(
        self, tmp_db: SoundCatalogDB, sample_records: list[PresetRecord]
    ) -> None:
        """Re-indexing same records doesn't increase count."""
        ids = [r.id for r in sample_records]
        descs = [r.description for r in sample_records]
        metas = [r.to_metadata() for r in sample_records]

        tmp_db.upsert_batch(ids, descs, metas)
        count1 = tmp_db.count()

        tmp_db.upsert_batch(ids, descs, metas)
        count2 = tmp_db.count()

        assert count1 == count2

    def test_index_stats_correct(
        self, tmp_db: SoundCatalogDB, sample_records: list[PresetRecord]
    ) -> None:
        """index_stats returns correct totals."""
        ids = [r.id for r in sample_records]
        descs = [r.description for r in sample_records]
        metas = [r.to_metadata() for r in sample_records]
        tmp_db.upsert_batch(ids, descs, metas)

        stats = index_stats(tmp_db)
        assert stats["total"] == 5
        assert stats["by_plugin"]["Omnisphere"] == 2
        assert stats["by_category"]["pad"] == 2
        assert stats["by_category"]["lead"] == 1

    def test_batch_efficiency(
        self, tmp_db: SoundCatalogDB
    ) -> None:
        """1000 records indexed in under 60 seconds."""
        records = [
            PresetRecord(
                id=f"test__preset_{i}",
                name=f"Test Preset {i}",
                plugin="TestPlugin",
                category="lead",
                description=f"Test preset {i}, lead, TestPlugin",
            )
            for i in range(1000)
        ]
        ids = [r.id for r in records]
        descs = [r.description for r in records]
        metas = [r.to_metadata() for r in records]

        start = time.time()
        tmp_db.upsert_batch(ids, descs, metas)
        elapsed = time.time() - start

        assert tmp_db.count() == 1000
        assert elapsed < 60, f"Batch took {elapsed:.1f}s (max 60s)"


# ---------------------------------------------------------------------------
# Integration: _collect_all_presets (real scan)
# ---------------------------------------------------------------------------


class TestCollectAllPresets:
    def test_collect_returns_records(self) -> None:
        """_collect_all_presets returns > 0 records."""
        records = _collect_all_presets()
        assert len(records) > 1000

    def test_collect_deduplicates(self) -> None:
        """All IDs are unique."""
        records = _collect_all_presets()
        ids = [r.id for r in records]
        assert len(ids) == len(set(ids))

    def test_collect_multiple_plugins(self) -> None:
        """Records span multiple plugins."""
        records = _collect_all_presets()
        plugins = {r.plugin for r in records}
        assert len(plugins) >= 10


# ---------------------------------------------------------------------------
# KB enrichment (real KB)
# ---------------------------------------------------------------------------


class TestKBEnrichment:
    def test_load_kb_returns_data(self) -> None:
        """_load_kb_enrichment returns data for known plugins."""
        kb = _load_kb_enrichment()
        # KB has 404 plugins, should load most of them
        assert len(kb) > 50

    def test_enriched_description_has_keywords(self) -> None:
        """Omnisphere preset description enriched with KB keywords."""
        kb = _load_kb_enrichment()
        record = PresetRecord(
            id="omnisphere__test",
            name="Test Pad",
            plugin="Omnisphere",
            category="pad",
            description="Test Pad, pad, Omnisphere",
        )
        enriched = _enrich_description(record, kb)
        # Should have more content than original
        assert len(enriched) > len(record.description)
