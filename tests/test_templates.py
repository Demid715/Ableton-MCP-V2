"""Tests for genre templates — mixing chains, mastering, session plans."""

import pytest

from src.plugin_intelligence.templates import GENRE_MIXING_OVERRIDES, GenreTemplates, _filter_chain_by_available


def _make_templates() -> GenreTemplates:
    return GenreTemplates()


# --- list_track_types / list_genres ---


def test_list_track_types():
    t = _make_templates()
    types = t.list_track_types()
    assert "vocal" in types
    assert "drums" in types
    assert "bass" in types
    assert "guitar" in types
    assert "synth" in types
    assert "master" in types


def test_list_genres():
    t = _make_templates()
    genres = t.list_genres()
    assert "rnb_modern" in genres
    assert "pop" in genres
    assert "trap" in genres
    assert "lofi_hiphop" in genres


# --- get_mixing_template ---


def test_mixing_template_vocal():
    t = _make_templates()
    chain = t.get_mixing_template("vocal")
    assert len(chain) > 0
    roles = [s["role"] for s in chain]
    assert "compression" in roles
    assert "eq" in roles or "subtractive_eq" in roles
    assert "reverb" in roles


def test_mixing_template_drums():
    t = _make_templates()
    chain = t.get_mixing_template("drums")
    assert len(chain) > 0
    roles = [s["role"] for s in chain]
    assert "compression" in roles


def test_mixing_template_bass():
    t = _make_templates()
    chain = t.get_mixing_template("bass")
    assert len(chain) > 0


def test_mixing_template_guitar():
    t = _make_templates()
    chain = t.get_mixing_template("guitar")
    assert len(chain) > 0


def test_mixing_template_synth():
    t = _make_templates()
    chain = t.get_mixing_template("synth")
    assert len(chain) > 0


def test_mixing_template_master():
    t = _make_templates()
    chain = t.get_mixing_template("master")
    assert len(chain) > 0
    roles = [s["role"] for s in chain]
    assert "limiter" in roles


def test_mixing_template_unknown_returns_empty():
    t = _make_templates()
    chain = t.get_mixing_template("nonexistent")
    assert chain == []


def test_mixing_template_case_insensitive():
    t = _make_templates()
    chain = t.get_mixing_template("Vocal")
    assert len(chain) > 0


def test_mixing_template_has_required_fields():
    t = _make_templates()
    chain = t.get_mixing_template("vocal")
    for step in chain:
        assert "step" in step
        assert "role" in step
        assert "plugins" in step
        assert "settings" in step
        assert isinstance(step["plugins"], list)
        assert len(step["plugins"]) > 0


def test_mixing_template_steps_ordered():
    t = _make_templates()
    chain = t.get_mixing_template("vocal")
    step_numbers = [s["step"] for s in chain]
    assert step_numbers == sorted(step_numbers)


# --- get_mixing_template with available_plugins filter ---


def test_mixing_template_with_available_plugins():
    t = _make_templates()
    chain = t.get_mixing_template("vocal", available_plugins=["FabFilter Pro-Q 3", "Valhalla VintageVerb"])
    for step in chain:
        assert "available" in step


def test_mixing_template_filters_to_available():
    t = _make_templates()
    chain = t.get_mixing_template("vocal", available_plugins=["Pro-Q"])
    eq_steps = [s for s in chain if "eq" in s["role"]]
    for step in eq_steps:
        if step["available"]:
            assert any("Pro-Q" in p for p in step["plugins"])


# --- get_mastering_chain ---


def test_mastering_chain_default():
    t = _make_templates()
    chain = t.get_mastering_chain()
    assert len(chain) > 0
    limiter = next(s for s in chain if s["role"] == "limiter")
    assert limiter["settings"]["target_lufs"] == -14.0


def test_mastering_chain_custom_lufs():
    t = _make_templates()
    chain = t.get_mastering_chain(target_lufs=-11.0)
    limiter = next(s for s in chain if s["role"] == "limiter")
    assert limiter["settings"]["target_lufs"] == -11.0


def test_mastering_chain_with_available_plugins():
    t = _make_templates()
    chain = t.get_mastering_chain(available_plugins=["Pro-L"])
    limiter_step = next(s for s in chain if s["role"] == "limiter")
    assert "available" in limiter_step


def test_mastering_chain_has_correct_order():
    t = _make_templates()
    chain = t.get_mastering_chain()
    roles = [s["role"] for s in chain]
    # Limiter should be last
    assert roles[-1] == "limiter"
    # EQ should be before compressor
    if "eq" in roles and "compression" in roles:
        assert roles.index("eq") < roles.index("compression")


# --- get_genre_template ---


def test_genre_template_rnb():
    t = _make_templates()
    tmpl = t.get_genre_template("rnb_modern")
    assert tmpl is not None
    assert tmpl["name"] == "Modern R&B / The Weeknd Style"
    assert "tracks" in tmpl
    assert len(tmpl["tracks"]) > 0


def test_genre_template_trap():
    t = _make_templates()
    tmpl = t.get_genre_template("trap")
    assert tmpl is not None
    assert tmpl["bpm_range"] == [130, 160]


def test_genre_template_pop():
    t = _make_templates()
    tmpl = t.get_genre_template("pop")
    assert tmpl is not None


def test_genre_template_lofi():
    t = _make_templates()
    tmpl = t.get_genre_template("lofi_hiphop")
    assert tmpl is not None
    assert "RC-20" in tmpl["notes"]


def test_genre_template_nonexistent():
    t = _make_templates()
    assert t.get_genre_template("nonexistent") is None


def test_genre_template_has_tracks_with_types():
    t = _make_templates()
    tmpl = t.get_genre_template("rnb_modern")
    for track in tmpl["tracks"]:
        assert "name" in track
        assert "type" in track
        assert "instruments" in track


# --- get_full_session_plan ---


def test_full_session_plan():
    t = _make_templates()
    plan = t.get_full_session_plan("rnb_modern")
    assert plan is not None
    assert plan["genre"] == "Modern R&B / The Weeknd Style"
    assert "tracks" in plan
    assert "master_chain" in plan
    assert len(plan["master_chain"]) > 0


def test_full_session_plan_tracks_have_chains():
    t = _make_templates()
    plan = t.get_full_session_plan("rnb_modern")
    for track in plan["tracks"]:
        assert "mixing_chain" in track
        assert isinstance(track["mixing_chain"], list)


def test_full_session_plan_with_available_plugins():
    t = _make_templates()
    plan = t.get_full_session_plan("rnb_modern", available_plugins=["Pro-Q", "Pro-L"])
    assert plan is not None
    # Master chain should have availability info
    for step in plan["master_chain"]:
        assert "available" in step


def test_full_session_plan_nonexistent_genre():
    t = _make_templates()
    assert t.get_full_session_plan("nonexistent") is None


# --- _filter_chain_by_available ---


def test_filter_chain_keeps_all_steps():
    chain = [
        {"step": 1, "role": "eq", "plugins": ["Pro-Q 3"], "settings": {}},
        {"step": 2, "role": "comp", "plugins": ["Pro-C 2"], "settings": {}},
    ]
    filtered = _filter_chain_by_available(chain, ["Pro-Q"])
    assert len(filtered) == 2


def test_filter_chain_marks_availability():
    chain = [
        {"step": 1, "role": "eq", "plugins": ["Pro-Q 3"], "settings": {}},
        {"step": 2, "role": "comp", "plugins": ["Pro-C 2"], "settings": {}},
    ]
    filtered = _filter_chain_by_available(chain, ["Pro-Q"])
    assert filtered[0]["available"] is True
    assert filtered[1]["available"] is False


def test_filter_chain_narrows_plugin_list():
    chain = [
        {"step": 1, "role": "eq", "plugins": ["Pro-Q 3", "Neutron EQ"], "settings": {}},
    ]
    filtered = _filter_chain_by_available(chain, ["Pro-Q"])
    assert filtered[0]["plugins"] == ["Pro-Q 3"]


# --- New genre templates ---


@pytest.mark.parametrize("genre", ["dark_rnb", "neo_soul", "drill", "house", "afrobeats", "reggaeton"])
def test_genre_template_new_genres(genre):
    """All new genre templates should exist and have valid structure."""
    t = _make_templates()
    tmpl = t.get_genre_template(genre)
    assert tmpl is not None, f"Genre '{genre}' should exist"
    assert "name" in tmpl
    assert "tracks" in tmpl
    assert len(tmpl["tracks"]) > 0
    assert "bpm_range" in tmpl


def test_list_genres_count():
    """Should list 10 genres total."""
    t = _make_templates()
    genres = t.list_genres()
    assert len(genres) == 10


@pytest.mark.parametrize("genre", ["dark_rnb", "neo_soul", "drill", "house", "afrobeats", "reggaeton"])
def test_full_session_plan_new_genres(genre):
    """Full session plan should work for all new genres."""
    t = _make_templates()
    plan = t.get_full_session_plan(genre)
    assert plan is not None
    assert "tracks" in plan
    assert "master_chain" in plan
    assert len(plan["master_chain"]) > 0


# --- Genre mixing overrides ---


def test_genre_overrides_has_key_genres():
    """GENRE_MIXING_OVERRIDES should contain key genres."""
    assert "dark_rnb" in GENRE_MIXING_OVERRIDES
    assert "trap" in GENRE_MIXING_OVERRIDES
    assert "drill" in GENRE_MIXING_OVERRIDES


def test_genre_overrides_dark_rnb_vocal():
    overrides = GENRE_MIXING_OVERRIDES["dark_rnb"]["vocal"]
    roles = {o["role"] for o in overrides}
    assert "compression" in roles
    assert "reverb" in roles


def test_mixing_template_with_genre_override():
    """get_mixing_template with genre should apply overrides."""
    t = _make_templates()
    chain = t.get_mixing_template("vocal", genre="dark_rnb")
    comp_steps = [s for s in chain if s["role"] == "compression"]
    assert len(comp_steps) > 0
    comp = comp_steps[0]
    assert comp.get("genre_override") == "dark_rnb"
    assert "TLA-100A" in comp["plugins"][0]


def test_mixing_template_without_genre_unchanged():
    """get_mixing_template without genre should return base template."""
    t = _make_templates()
    chain = t.get_mixing_template("vocal")
    for step in chain:
        assert "genre_override" not in step


def test_mixing_template_unknown_genre_unchanged():
    """Unknown genre should return base template unchanged."""
    t = _make_templates()
    chain = t.get_mixing_template("vocal", genre="nonexistent_genre_xyz")
    for step in chain:
        assert "genre_override" not in step


def test_mixing_template_genre_preserves_structure():
    """Genre override should preserve chain step structure."""
    t = _make_templates()
    chain = t.get_mixing_template("drums", genre="trap")
    for step in chain:
        assert "step" in step
        assert "role" in step
        assert "plugins" in step
        assert "settings" in step


def test_mixing_template_genre_does_not_mutate_base():
    """Genre override should not mutate the base MIXING_TEMPLATES."""
    t = _make_templates()
    base_chain = t.get_mixing_template("vocal")
    _override_chain = t.get_mixing_template("vocal", genre="dark_rnb")
    base_chain_2 = t.get_mixing_template("vocal")
    assert base_chain == base_chain_2


@pytest.mark.parametrize("genre", ["dark_rnb", "trap", "pop", "neo_soul", "drill"])
def test_mixing_template_genre_all(genre):
    """All override genres should work without errors."""
    t = _make_templates()
    chain = t.get_mixing_template("vocal", genre=genre)
    assert len(chain) > 0
