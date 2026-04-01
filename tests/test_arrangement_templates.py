"""Tests for Arrangement Structure Templates (Task 28)."""

from src.orchestrator.arrangement_templates import (
    ARRANGEMENT_TEMPLATES,
    get_arrangement_template,
    get_genre_template,
    list_templates,
)


class TestStandardTemplate:
    """Standard template IVCBVCO with correct lengths."""

    def test_standard_has_7_sections(self):
        t = get_arrangement_template("standard")
        assert len(t["sections"]) == 7

    def test_standard_section_names(self):
        t = get_arrangement_template("standard")
        names = [s["name"] for s in t["sections"]]
        assert "Intro" in names
        assert "Verse 1" in names
        assert "Chorus 1" in names
        assert "Bridge" in names
        assert "Outro" in names

    def test_standard_total_bars(self):
        t = get_arrangement_template("standard")
        total = sum(s["bars"] for s in t["sections"])
        assert total == t["total_bars"]
        assert total == 72

    def test_standard_energy_progression(self):
        """Energy should rise from intro to chorus, drop at bridge."""
        t = get_arrangement_template("standard")
        sections = {s["name"]: s for s in t["sections"]}
        assert sections["Intro"]["energy"] < sections["Chorus 1"]["energy"]
        assert sections["Bridge"]["energy"] < sections["Chorus 1"]["energy"]
        assert sections["Outro"]["energy"] < sections["Verse 1"]["energy"]

    def test_standard_sections_have_active_tracks(self):
        t = get_arrangement_template("standard")
        for s in t["sections"]:
            assert "active_tracks" in s
            assert len(s["active_tracks"]) >= 1

    def test_standard_sections_have_automation_hints(self):
        t = get_arrangement_template("standard")
        for s in t["sections"]:
            assert "automation_hints" in s
            assert isinstance(s["automation_hints"], dict)


class TestGenreSpecificTemplate:
    """Genre-specific templates must differ."""

    def test_trap_not_equal_rnb(self):
        trap = get_genre_template("trap")
        rnb = get_genre_template("dark_rnb")
        # Trap uses extended (more sections), RnB uses standard
        assert len(trap["sections"]) != len(rnb["sections"])

    def test_trap_uses_extended(self):
        trap = get_genre_template("trap")
        assert len(trap["sections"]) >= 8  # Extended has more sections

    def test_lofi_uses_minimal(self):
        lofi = get_genre_template("lofi_hiphop")
        assert lofi["total_bars"] <= 60  # Minimal is shorter

    def test_dark_rnb_intro_override(self):
        rnb = get_genre_template("dark_rnb")
        intro = next(s for s in rnb["sections"] if s["name"] == "Intro")
        assert intro["energy"] == 0.2
        assert "dark_sweep_up" in str(intro.get("automation_hints", {}))

    def test_drill_shorter_verses(self):
        drill = get_genre_template("drill")
        verse = next(s for s in drill["sections"] if s["name"] == "Verse 1")
        assert verse["bars"] == 8  # Override from 16 to 8


class TestTemplateAutomationPresets:
    """Each section should have automation hints."""

    def test_intro_has_fade_in(self):
        t = get_arrangement_template("standard")
        intro = next(s for s in t["sections"] if s["name"] == "Intro")
        hints = intro["automation_hints"]
        assert "volume" in hints
        assert hints["volume"] == "fade_in"

    def test_outro_has_fade_out(self):
        t = get_arrangement_template("standard")
        outro = next(s for s in t["sections"] if s["name"] == "Outro")
        hints = outro["automation_hints"]
        assert "volume" in hints
        assert hints["volume"] == "fade_out"

    def test_chorus_has_full_volume(self):
        t = get_arrangement_template("standard")
        chorus = next(s for s in t["sections"] if s["name"] == "Chorus 1")
        hints = chorus["automation_hints"]
        assert hints.get("volume") == "full"


class TestAllTemplatesValid:
    """All 4+ templates must be valid."""

    def test_at_least_4_templates(self):
        assert len(ARRANGEMENT_TEMPLATES) >= 4

    def test_list_templates(self):
        templates = list_templates()
        assert len(templates) >= 4
        names = {t["name"] for t in templates}
        assert "standard" in names
        assert "extended" in names
        assert "minimal" in names
        assert "experimental" in names

    def test_all_templates_have_sections(self):
        for name, t in ARRANGEMENT_TEMPLATES.items():
            assert len(t["sections"]) >= 3, f"{name} has too few sections"
            for s in t["sections"]:
                assert "name" in s
                assert "bars" in s
                assert "energy" in s
                assert "active_tracks" in s
                assert "automation_hints" in s

    def test_unknown_template_fallback(self):
        t = get_arrangement_template("nonexistent_xyz")
        assert t["name"] == "Standard (IVCBVCO)"

    def test_no_mutation_of_originals(self):
        """Genre overrides must not mutate original template."""
        before = ARRANGEMENT_TEMPLATES["standard"]["sections"][0]["bars"]
        get_genre_template("dark_rnb")
        after = ARRANGEMENT_TEMPLATES["standard"]["sections"][0]["bars"]
        assert before == after
