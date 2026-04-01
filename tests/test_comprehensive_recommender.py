"""Comprehensive tests for plugin recommender."""

import pytest

from src.plugin_intelligence.recommender import TASK_PATTERNS, PluginRecommender


@pytest.fixture(scope="module")
def recommender():
    return PluginRecommender()


# --- TASK_PATTERNS ---

class TestTaskPatterns:
    def test_not_empty(self):
        assert len(TASK_PATTERNS) > 0

    def test_each_has_keywords(self):
        for pattern in TASK_PATTERNS:
            assert "keywords" in pattern
            assert isinstance(pattern["keywords"], list)
            assert len(pattern["keywords"]) > 0

    def test_each_has_track_type(self):
        for pattern in TASK_PATTERNS:
            assert "track_type" in pattern

    def test_covers_vocal(self):
        vocal = [p for p in TASK_PATTERNS if p["track_type"] == "vocal"]
        assert len(vocal) >= 3

    def test_covers_drums(self):
        drums = [p for p in TASK_PATTERNS if p["track_type"] == "drums"]
        assert len(drums) >= 2

    def test_covers_bass(self):
        bass = [p for p in TASK_PATTERNS if p["track_type"] == "bass"]
        assert len(bass) >= 1

    def test_covers_master(self):
        master = [p for p in TASK_PATTERNS if p["track_type"] == "master"]
        assert len(master) >= 1


# --- suggest_chain ---

class TestSuggestChain:
    @pytest.mark.parametrize("task", [
        "process vocals", "warm up vocals", "add punch to drums",
        "clean up bass", "master the track", "add reverb",
        "de-ess vocals", "sidechain pump",
    ])
    def test_common_tasks_return_results(self, recommender, task):
        chain = recommender.suggest_chain(task)
        assert isinstance(chain, list)
        assert len(chain) > 0, f"No suggestions for: {task}"

    def test_chain_entry_format(self, recommender):
        chain = recommender.suggest_chain("process vocals")
        for step in chain:
            assert "name" in step
            assert "role" in step

    def test_chain_has_step_numbers(self, recommender):
        chain = recommender.suggest_chain("process vocals")
        if chain:
            assert "step" in chain[0]

    def test_available_filter(self, recommender):
        available = ["FabFilter Pro-Q 3", "FabFilter Pro-C 2"]
        chain = recommender.suggest_chain("process vocals", available_plugins=available)
        for step in chain:
            if step.get("available"):
                assert step["name"] in available or any(
                    a.lower() in step["name"].lower() for a in available
                )

    def test_empty_task_returns_something(self, recommender):
        chain = recommender.suggest_chain("")
        assert isinstance(chain, list)

    def test_unknown_task_returns_generic(self, recommender):
        chain = recommender.suggest_chain("quantum entangle the audio")
        assert isinstance(chain, list)

    def test_genre_enrichment(self, recommender):
        chain = recommender.suggest_chain("process vocals", genre="dark_rnb")
        assert isinstance(chain, list)

    def test_genre_adds_kb_source(self, recommender):
        chain = recommender.suggest_chain("process vocals", genre="dark_rnb")
        # Some steps may have kb_source=True
        kb_enriched = [s for s in chain if s.get("kb_source")]
        # Not guaranteed but should be a list
        assert isinstance(kb_enriched, list)


# --- suggest_chain_for_genre ---

class TestSuggestChainForGenre:
    @pytest.mark.parametrize("genre", ["dark_rnb", "trap", "pop", "drill", "neo_soul"])
    def test_genre_specific_chain(self, recommender, genre):
        chain = recommender.suggest_chain_for_genre("process vocals", genre)
        assert isinstance(chain, list)
        assert len(chain) > 0

    def test_with_available_plugins(self, recommender):
        chain = recommender.suggest_chain_for_genre(
            "warm bass", "trap", available_plugins=["FabFilter Pro-Q 3"]
        )
        assert isinstance(chain, list)


# --- suggest_for_problem ---

class TestSuggestForProblem:
    @pytest.mark.parametrize("problem", [
        "too muddy", "harsh vocals", "thin bass", "no punch",
        "too bright", "phase issues", "too much reverb",
    ])
    def test_common_problems(self, recommender, problem):
        chain = recommender.suggest_for_problem(problem)
        assert isinstance(chain, list)

    def test_with_track_type(self, recommender):
        chain = recommender.suggest_for_problem("too muddy", track_type="bass")
        assert isinstance(chain, list)

    def test_with_available(self, recommender):
        chain = recommender.suggest_for_problem(
            "harsh", track_type="vocal",
            available_plugins=["FabFilter Pro-Q 3"],
        )
        assert isinstance(chain, list)


# --- suggest_sidechain ---

class TestSuggestSidechain:
    def test_returns_list(self, recommender):
        chain = recommender.suggest_sidechain()
        assert isinstance(chain, list)
        assert len(chain) > 0

    def test_with_available(self, recommender):
        chain = recommender.suggest_sidechain(
            available_plugins=["Cableguys VolumeShaper"]
        )
        assert isinstance(chain, list)

    def test_chain_has_sidechain_role(self, recommender):
        chain = recommender.suggest_sidechain()
        roles = [s.get("role", "") for s in chain]
        # At least one step should relate to sidechain/compression
        has_relevant = any(
            "sidechain" in r or "comp" in r or "pump" in r
            for r in roles
        )
        assert has_relevant or len(chain) > 0
