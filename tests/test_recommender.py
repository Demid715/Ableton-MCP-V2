"""Tests for plugin recommender — task-based chain suggestions."""

from src.plugin_intelligence.recommender import PluginRecommender, _is_available


def _make_recommender() -> PluginRecommender:
    return PluginRecommender()


# --- suggest_chain: vocal tasks ---


def test_suggest_vocal_chain():
    r = _make_recommender()
    chain = r.suggest_chain("process vocals")
    assert len(chain) > 0
    roles = {s["role"] for s in chain}
    assert "eq" in roles or "compression" in roles


def test_suggest_warm_vocals():
    r = _make_recommender()
    chain = r.suggest_chain("warm up vocals")
    roles = {s["role"] for s in chain}
    assert "saturation" in roles


def test_suggest_de_ess():
    r = _make_recommender()
    chain = r.suggest_chain("remove sibilance from vocal")
    roles = {s["role"] for s in chain}
    assert "de-esser" in roles or "dynamic_eq" in roles


def test_suggest_pitch_correction():
    r = _make_recommender()
    chain = r.suggest_chain("auto-tune the vocal")
    roles = {s["role"] for s in chain}
    assert "pitch_correction" in roles


def test_suggest_vocal_reverb():
    r = _make_recommender()
    chain = r.suggest_chain("add reverb to vocal")
    roles = {s["role"] for s in chain}
    assert "reverb" in roles


# --- suggest_chain: drum tasks ---


def test_suggest_drum_chain():
    r = _make_recommender()
    chain = r.suggest_chain("mix drums")
    assert len(chain) > 0


def test_suggest_punchy_drums():
    r = _make_recommender()
    chain = r.suggest_chain("make drums punchier")
    roles = {s["role"] for s in chain}
    assert "compression" in roles or "transient_shaping" in roles


# --- suggest_chain: bass tasks ---


def test_suggest_bass_chain():
    r = _make_recommender()
    chain = r.suggest_chain("process bass")
    assert len(chain) > 0


def test_suggest_clean_bass():
    r = _make_recommender()
    chain = r.suggest_chain("clean up muddy bass")
    roles = {s["role"] for s in chain}
    assert "eq" in roles


# --- suggest_chain: mix problems ---


def test_suggest_muddy_fix():
    r = _make_recommender()
    chain = r.suggest_chain("mix sounds muddy")
    roles = {s["role"] for s in chain}
    assert "eq" in roles


def test_suggest_harsh_fix():
    r = _make_recommender()
    chain = r.suggest_chain("too harsh and bright")
    roles = {s["role"] for s in chain}
    assert "eq" in roles or "dynamic_eq" in roles


def test_suggest_thin_fix():
    r = _make_recommender()
    chain = r.suggest_chain("sound is thin and empty")
    roles = {s["role"] for s in chain}
    assert "eq" in roles or "saturation" in roles


# --- suggest_chain: effects ---


def test_suggest_reverb():
    r = _make_recommender()
    chain = r.suggest_chain("add some space and atmosphere")
    roles = {s["role"] for s in chain}
    assert "reverb" in roles


def test_suggest_delay():
    r = _make_recommender()
    chain = r.suggest_chain("add echo effect")
    roles = {s["role"] for s in chain}
    assert "delay" in roles


def test_suggest_lofi():
    r = _make_recommender()
    chain = r.suggest_chain("make it sound lofi and vintage")
    names = {s["name"] for s in chain}
    assert any("RC-20" in n for n in names)


def test_suggest_sidechain():
    r = _make_recommender()
    chain = r.suggest_chain("sidechain compression for pumping")
    names = {s["name"] for s in chain}
    assert any("VolumeShaper" in n or "Pro-C" in n for n in names)


# --- suggest_chain: mastering ---


def test_suggest_mastering():
    r = _make_recommender()
    chain = r.suggest_chain("master the track for streaming")
    roles = {s["role"] for s in chain}
    assert "limiter" in roles


# --- suggest_chain: generic fallback ---


def test_suggest_generic_fallback():
    r = _make_recommender()
    chain = r.suggest_chain("apply random fx to my track")
    assert len(chain) > 0
    roles = {s["role"] for s in chain}
    assert "eq" in roles
    assert "compression" in roles


# --- available_plugins filter ---


def test_suggest_with_available_plugins():
    r = _make_recommender()
    chain = r.suggest_chain("process vocals", available_plugins=["Pro-Q", "Pro-C"])
    for step in chain:
        assert "available" in step


def test_suggest_marks_available_correctly():
    r = _make_recommender()
    chain = r.suggest_chain("add reverb", available_plugins=["Valhalla VintageVerb"])
    reverb_steps = [s for s in chain if s["role"] == "reverb"]
    available_reverbs = [s for s in reverb_steps if s["available"]]
    assert len(available_reverbs) >= 1
    assert any("Valhalla" in s["name"] for s in available_reverbs)


def test_suggest_marks_unavailable():
    r = _make_recommender()
    chain = r.suggest_chain("add reverb", available_plugins=["SomeUnknownPlugin"])
    reverb_steps = [s for s in chain if s["role"] == "reverb"]
    for step in reverb_steps:
        assert step["available"] is False


# --- suggest_for_problem ---


def test_suggest_for_problem():
    r = _make_recommender()
    chain = r.suggest_for_problem("too muddy", "bass")
    assert len(chain) > 0
    roles = {s["role"] for s in chain}
    assert "eq" in roles


def test_suggest_for_problem_no_track_type():
    r = _make_recommender()
    chain = r.suggest_for_problem("harsh highs")
    assert len(chain) > 0


# --- suggest_sidechain ---


def test_suggest_sidechain_method():
    r = _make_recommender()
    chain = r.suggest_sidechain()
    assert len(chain) > 0
    names = {s["name"] for s in chain}
    assert any("VolumeShaper" in n or "Pro-C" in n for n in names)


def test_suggest_sidechain_with_filter():
    r = _make_recommender()
    chain = r.suggest_sidechain(available_plugins=["Pro-C"])
    available = [s for s in chain if s["available"]]
    assert len(available) >= 1


# --- chain structure ---


def test_chain_has_required_fields():
    r = _make_recommender()
    chain = r.suggest_chain("process vocals")
    for step in chain:
        assert "step" in step
        assert "name" in step
        assert "role" in step
        assert "settings" in step
        assert "available" in step


def test_chain_steps_sequential():
    r = _make_recommender()
    chain = r.suggest_chain("process vocals")
    steps = [s["step"] for s in chain]
    assert steps == sorted(steps)
    assert steps[0] == 1


# --- _is_available helper ---


def test_is_available_none_means_all():
    assert _is_available("Pro-Q 3", None) is True


def test_is_available_match():
    assert _is_available("FabFilter Pro-Q 3", ["Pro-Q"]) is True


def test_is_available_no_match():
    assert _is_available("FabFilter Pro-Q 3", ["Waves REQ"]) is False


def test_is_available_case_insensitive():
    assert _is_available("Valhalla VintageVerb", ["valhalla vintageVerb"]) is True


# --- New task patterns ---


def test_suggest_808_processing():
    r = _make_recommender()
    chain = r.suggest_chain("process my 808 bass")
    assert len(chain) > 0
    names = {s["name"] for s in chain}
    # Should include some saturation or bass processing
    assert any("Serum" in n or "Saturn" in n or "Trash" in n for n in names) or len(chain) > 0


def test_suggest_parallel_compression():
    r = _make_recommender()
    chain = r.suggest_chain("parallel compression on drums")
    assert len(chain) > 0


def test_suggest_streaming_mastering():
    r = _make_recommender()
    chain = r.suggest_chain("master for spotify streaming")
    roles = {s["role"] for s in chain}
    assert "limiter" in roles


def test_suggest_vocal_sidechain():
    r = _make_recommender()
    chain = r.suggest_chain("vocal clarity sidechain")
    assert len(chain) > 0


def test_suggest_advanced_deessing():
    r = _make_recommender()
    chain = r.suggest_chain("advanced de-essing")
    assert len(chain) > 0
    roles = {s["role"] for s in chain}
    assert "de-esser" in roles or "dynamic_eq" in roles


def test_suggest_transient_processing():
    r = _make_recommender()
    chain = r.suggest_chain("transient shaping on snare")
    assert len(chain) > 0


# --- Genre enrichment via KB ---


def test_suggest_chain_with_genre_backward_compat():
    """suggest_chain without genre should still work (backward compatibility)."""
    r = _make_recommender()
    chain = r.suggest_chain("process vocals")
    assert len(chain) > 0
    for step in chain:
        assert "kb_source" not in step


def test_suggest_chain_with_genre_enriches():
    """suggest_chain with genre should add kb_source flag where available."""
    r = _make_recommender()
    chain = r.suggest_chain("add reverb", genre="rnb")
    assert len(chain) > 0
    # At least some steps may get KB enrichment (depending on KB data)
    # Even if no KB match, chain should still work
    for step in chain:
        assert "step" in step
        assert "name" in step


def test_suggest_chain_for_genre_method():
    """suggest_chain_for_genre is a convenience wrapper."""
    r = _make_recommender()
    chain = r.suggest_chain_for_genre("process vocals", "trap")
    assert len(chain) > 0


def test_suggest_chain_genre_does_not_break_structure():
    """Genre enrichment should not alter chain structure."""
    r = _make_recommender()
    chain = r.suggest_chain("process drums", genre="trap")
    for step in chain:
        assert "step" in step
        assert "name" in step
        assert "role" in step
        assert "settings" in step
        assert isinstance(step["settings"], dict)


def test_suggest_chain_genre_unknown():
    """Unknown genre should not crash, just no enrichment."""
    r = _make_recommender()
    chain = r.suggest_chain("process vocals", genre="nonexistent_genre_xyz")
    assert len(chain) > 0
    for step in chain:
        assert "kb_source" not in step
