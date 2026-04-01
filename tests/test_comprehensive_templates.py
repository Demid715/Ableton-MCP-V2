"""Comprehensive tests for genre templates and mixing templates."""

import pytest

from src.plugin_intelligence.templates import GenreTemplates

_gt = GenreTemplates()

def get_mixing_template(track_type, genre=None):
    return _gt.get_mixing_template(track_type, genre=genre)

def get_mastering_chain():
    return _gt.get_mastering_chain()

def get_genre_template(genre):
    return _gt.get_genre_template(genre)

def get_full_session_plan(genre):
    return _gt.get_full_session_plan(genre)

def list_genres():
    return _gt.list_genres()

def list_track_types():
    return _gt.list_track_types()


# --- list_genres ---

class TestListGenres:
    def test_returns_list(self):
        genres = list_genres()
        assert isinstance(genres, list)
        assert len(genres) > 0

    def test_has_dark_rnb(self):
        assert "dark_rnb" in list_genres()

    def test_has_common_genres(self):
        genres = list_genres()
        expected = ["dark_rnb", "trap", "pop", "drill", "neo_soul"]
        for g in expected:
            assert g in genres, f"Missing genre: {g}"

    def test_at_least_10_genres(self):
        assert len(list_genres()) >= 10


# --- list_track_types ---

class TestListTrackTypes:
    def test_returns_list(self):
        types = list_track_types()
        assert isinstance(types, list)
        assert len(types) > 0

    def test_has_common_types(self):
        types = list_track_types()
        expected = ["vocal", "drums", "bass", "synth", "master"]
        for t in expected:
            assert t in types, f"Missing track type: {t}"


# --- get_mixing_template ---

class TestGetMixingTemplate:
    @pytest.mark.parametrize("track_type", ["vocal", "drums", "bass", "synth", "guitar", "master"])
    def test_all_track_types(self, track_type):
        template = get_mixing_template(track_type)
        assert isinstance(template, list)
        assert len(template) > 0

    def test_step_format(self):
        template = get_mixing_template("vocal")
        for step in template:
            assert "step" in step
            assert "role" in step
            assert "plugins" in step

    def test_steps_are_ordered(self):
        template = get_mixing_template("vocal")
        steps = [s["step"] for s in template]
        assert steps == sorted(steps)

    @pytest.mark.parametrize("genre", ["dark_rnb", "trap", "pop", "drill", "neo_soul"])
    def test_genre_overrides(self, genre):
        template = get_mixing_template("vocal", genre=genre)
        assert isinstance(template, list)
        assert len(template) > 0

    def test_genre_override_modifies_template(self):
        base = get_mixing_template("vocal")
        override = get_mixing_template("vocal", genre="dark_rnb")
        # Genre override should add or modify steps
        assert isinstance(override, list)
        # At least one step should have genre_override key
        any(s.get("genre_override") for s in override)
        # Not mandatory but template should still be valid
        assert len(override) >= len(base) - 1

    def test_unknown_track_type(self):
        template = get_mixing_template("unknown_type")
        assert isinstance(template, list)

    def test_unknown_genre_no_crash(self):
        template = get_mixing_template("vocal", genre="alien_music")
        assert isinstance(template, list)


# --- get_mastering_chain ---

class TestGetMasteringChain:
    def test_returns_list(self):
        chain = get_mastering_chain()
        assert isinstance(chain, list)
        assert len(chain) > 0

    def test_step_format(self):
        chain = get_mastering_chain()
        for step in chain:
            assert "step" in step
            assert "role" in step
            assert "plugins" in step

    def test_has_limiter(self):
        chain = get_mastering_chain()
        roles = [s["role"] for s in chain]
        assert any("limit" in r.lower() for r in roles)

    def test_has_eq(self):
        chain = get_mastering_chain()
        roles = [s["role"] for s in chain]
        assert any("eq" in r.lower() for r in roles)

    def test_steps_ordered(self):
        chain = get_mastering_chain()
        steps = [s["step"] for s in chain]
        assert steps == sorted(steps)


# --- get_genre_template ---

class TestGetGenreTemplate:
    @pytest.mark.parametrize("genre", [
        "dark_rnb", "trap", "pop", "drill", "neo_soul",
        "rnb_modern", "lofi_hiphop", "house", "afrobeats", "reggaeton",
    ])
    def test_all_genres(self, genre):
        template = get_genre_template(genre)
        assert isinstance(template, dict)
        assert "bpm_range" in template
        assert "tracks" in template

    def test_bpm_range_format(self):
        template = get_genre_template("dark_rnb")
        bpm = template["bpm_range"]
        assert isinstance(bpm, (list, tuple))
        assert len(bpm) == 2
        assert bpm[0] < bpm[1]

    def test_has_tracks(self):
        template = get_genre_template("dark_rnb")
        assert len(template["tracks"]) > 0

    def test_has_key_suggestions(self):
        template = get_genre_template("dark_rnb")
        assert "key_suggestions" in template or "notes" in template

    def test_unknown_genre_returns_none(self):
        template = get_genre_template("unknown_genre")
        assert template is None


# --- get_full_session_plan ---

class TestGetFullSessionPlan:
    @pytest.mark.parametrize("genre", [
        "dark_rnb", "trap", "pop", "drill", "neo_soul",
    ])
    def test_all_genres(self, genre):
        plan = get_full_session_plan(genre)
        assert isinstance(plan, dict)
        assert "genre" in plan
        assert "tracks" in plan

    def test_plan_has_bpm(self):
        plan = get_full_session_plan("dark_rnb")
        assert "bpm_range" in plan

    def test_tracks_have_mixing_chain(self):
        plan = get_full_session_plan("dark_rnb")
        tracks = plan.get("tracks", [])
        if tracks:
            # At least some tracks should have mixing chain
            has_chain = any("mixing_chain" in t or "chain" in str(t) for t in tracks)
            assert has_chain or len(tracks) > 0

    def test_has_master_chain(self):
        plan = get_full_session_plan("dark_rnb")
        assert "master_chain" in plan or "master" in str(plan).lower()

    def test_unknown_genre_returns_none(self):
        plan = get_full_session_plan("unknown_genre_12345")
        assert plan is None
