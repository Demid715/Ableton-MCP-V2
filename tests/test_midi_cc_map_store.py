"""Tests for Task 17: CC Mapping Store (SQLite)."""

import sqlite3
from pathlib import Path

import pytest

from src.midi_bridge.cc_map_store import CCMapStore


@pytest.fixture
def store(tmp_path: Path) -> CCMapStore:
    db = tmp_path / "test_cc.sqlite"
    return CCMapStore(db_path=db)


# ===========================================================================
# Test: CRUD operations
# ===========================================================================


class TestCreate:
    def test_create_mapping(self, store: CCMapStore) -> None:
        """Creates mapping and returns ID."""
        map_id = store.create("Serum", "Cutoff", cc_number=74)
        assert map_id >= 1

    def test_create_with_all_fields(self, store: CCMapStore) -> None:
        """All fields stored correctly."""
        map_id = store.create(
            "Serum", "Resonance", cc_number=71,
            channel=1, min_value=0.0, max_value=0.8, description="Filter reso",
        )
        m = store.get(map_id)
        assert m is not None
        assert m["plugin_name"] == "Serum"
        assert m["param_name"] == "Resonance"
        assert m["cc_number"] == 71
        assert m["channel"] == 1
        assert m["min_value"] == 0.0
        assert m["max_value"] == 0.8
        assert m["description"] == "Filter reso"

    def test_create_duplicate_raises(self, store: CCMapStore) -> None:
        """Duplicate (plugin, param, channel) raises IntegrityError."""
        store.create("Serum", "Cutoff", cc_number=74, channel=0)
        with pytest.raises(sqlite3.IntegrityError):
            store.create("Serum", "Cutoff", cc_number=75, channel=0)

    def test_create_same_param_different_channel(self, store: CCMapStore) -> None:
        """Same param on different channels is OK."""
        id1 = store.create("Serum", "Cutoff", cc_number=74, channel=0)
        id2 = store.create("Serum", "Cutoff", cc_number=75, channel=1)
        assert id1 != id2


class TestGet:
    def test_get_existing(self, store: CCMapStore) -> None:
        """Get returns stored mapping."""
        map_id = store.create("Vital", "Volume", cc_number=7)
        m = store.get(map_id)
        assert m is not None
        assert m["plugin_name"] == "Vital"

    def test_get_nonexistent(self, store: CCMapStore) -> None:
        """Returns None for unknown ID."""
        assert store.get(999) is None

    def test_get_by_cc(self, store: CCMapStore) -> None:
        """Lookup by channel + CC number."""
        store.create("Serum", "Cutoff", cc_number=74, channel=0)
        m = store.get_by_cc(0, 74)
        assert m is not None
        assert m["plugin_name"] == "Serum"
        assert m["param_name"] == "Cutoff"

    def test_get_by_cc_not_found(self, store: CCMapStore) -> None:
        """Returns None for unknown CC."""
        assert store.get_by_cc(0, 99) is None


class TestList:
    def test_list_all(self, store: CCMapStore) -> None:
        """Lists all mappings."""
        store.create("Serum", "Cutoff", cc_number=74)
        store.create("Serum", "Resonance", cc_number=71)
        store.create("Vital", "Volume", cc_number=7)

        all_maps = store.list_all()
        assert len(all_maps) == 3

    def test_list_by_plugin(self, store: CCMapStore) -> None:
        """Filter by plugin name."""
        store.create("Serum", "Cutoff", cc_number=74)
        store.create("Serum", "Resonance", cc_number=71)
        store.create("Vital", "Volume", cc_number=7)

        serum_maps = store.list_all(plugin_name="Serum")
        assert len(serum_maps) == 2
        assert all(m["plugin_name"] == "Serum" for m in serum_maps)

    def test_list_empty(self, store: CCMapStore) -> None:
        """Empty store returns empty list."""
        assert store.list_all() == []

    def test_list_sorted_by_cc(self, store: CCMapStore) -> None:
        """Results sorted by cc_number within plugin."""
        store.create("Serum", "B", cc_number=80)
        store.create("Serum", "A", cc_number=10)
        maps = store.list_all(plugin_name="Serum")
        assert maps[0]["cc_number"] < maps[1]["cc_number"]


class TestDelete:
    def test_delete_existing(self, store: CCMapStore) -> None:
        """Delete returns True and removes mapping."""
        map_id = store.create("Serum", "Cutoff", cc_number=74)
        assert store.delete(map_id) is True
        assert store.get(map_id) is None

    def test_delete_nonexistent(self, store: CCMapStore) -> None:
        """Delete returns False for unknown ID."""
        assert store.delete(999) is False

    def test_delete_by_plugin(self, store: CCMapStore) -> None:
        """Delete all mappings for a plugin."""
        store.create("Serum", "A", cc_number=1)
        store.create("Serum", "B", cc_number=2)
        store.create("Vital", "C", cc_number=3)

        count = store.delete_by_plugin("Serum")
        assert count == 2
        assert len(store.list_all()) == 1
        assert store.list_all()[0]["plugin_name"] == "Vital"


# ===========================================================================
# Test: Persistence
# ===========================================================================


class TestPersistence:
    def test_data_persists(self, tmp_path: Path) -> None:
        """Data survives close + reopen."""
        db = tmp_path / "persist.sqlite"

        store1 = CCMapStore(db_path=db)
        store1.create("Serum", "Cutoff", cc_number=74)
        store1.close()

        store2 = CCMapStore(db_path=db)
        maps = store2.list_all()
        assert len(maps) == 1
        assert maps[0]["plugin_name"] == "Serum"
        store2.close()

    def test_table_created_automatically(self, tmp_path: Path) -> None:
        """Table created on first init."""
        db = tmp_path / "new.sqlite"
        store = CCMapStore(db_path=db)
        assert db.exists()
        store.close()
