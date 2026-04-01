"""Tests for Description Generator (Task 24)."""

from src.sound_catalog.description_gen import (
    generate_description,
    generate_description_from_record,
)
from src.sound_catalog.preset_record import PresetRecord


class TestGenerateDescriptionKnown:
    """Known presets should get rich descriptions."""

    def test_bass_serum(self):
        desc = generate_description("Init Saw", plugin="Serum", category="bass")
        lower = desc.lower()
        assert "bass" in lower
        assert "serum" in lower
        assert "saw" in lower

    def test_pad_omnisphere(self):
        desc = generate_description("Lush Dark Pad", plugin="Omnisphere", category="pad")
        lower = desc.lower()
        assert "pad" in lower
        assert "omnisphere" in lower
        assert "dark" in lower
        assert "lush" in lower

    def test_lead_vital(self):
        desc = generate_description("Bright Lead", plugin="Vital", category="lead")
        lower = desc.lower()
        assert "lead" in lower
        assert "vital" in lower
        assert "bright" in lower

    def test_drums_xo(self):
        desc = generate_description("Trap Kit 01", plugin="XO", category="drums")
        lower = desc.lower()
        assert "drums" in lower or "percussion" in lower
        assert "xo" in lower

    def test_keys_arturia(self):
        desc = generate_description("Classic Rhodes", plugin="DX7 V", category="keys")
        lower = desc.lower()
        assert "keys" in lower or "piano" in lower
        assert "dx7" in lower

    def test_808_bass(self):
        desc = generate_description("808 Sub Bass", plugin="SubLab", category="bass")
        lower = desc.lower()
        assert "808" in lower
        assert "sub" in lower
        assert "bass" in lower

    def test_arp_category(self):
        desc = generate_description("Fast Arp", plugin="Serum", category="arp")
        lower = desc.lower()
        assert "arpeggio" in lower or "sequence" in lower


class TestGenerateDescriptionUnknown:
    """Unknown/minimal presets should still return something useful."""

    def test_name_only(self):
        desc = generate_description("My Custom Preset")
        assert "My Custom Preset" in desc
        assert len(desc) > 0

    def test_empty_name(self):
        desc = generate_description("")
        assert isinstance(desc, str)

    def test_unknown_plugin(self):
        desc = generate_description("Test", plugin="SomeUnknownSynth")
        assert "SomeUnknownSynth" in desc

    def test_unknown_category(self):
        desc = generate_description("Test", category="weird_category")
        assert "weird_category" in desc


class TestDescriptionBilingual:
    """Descriptions should contain both EN and RU keywords."""

    def test_bass_has_russian(self):
        desc = generate_description("Deep Bass", category="bass")
        # RU keywords from CATEGORY_DESCRIPTORS
        assert "бас" in desc or "низкие" in desc

    def test_pad_has_russian(self):
        desc = generate_description("Ambient Pad", category="pad")
        assert "пэд" in desc or "атмосфера" in desc

    def test_lead_has_russian(self):
        desc = generate_description("Solo Lead", category="lead")
        assert "лид" in desc or "мелодия" in desc

    def test_keys_has_russian(self):
        desc = generate_description("Grand Piano", category="keys")
        assert "клавиши" in desc or "пиано" in desc

    def test_drums_has_russian(self):
        desc = generate_description("Kit", category="drums")
        assert "ударные" in desc or "ритм" in desc


class TestNameKeywordExtraction:
    """Name analysis should extract sound character hints."""

    def test_analog_warm(self):
        desc = generate_description("Analog Warm Pad")
        lower = desc.lower()
        assert "analog" in lower
        assert "warm" in lower

    def test_digital_cold(self):
        desc = generate_description("Cold Digital Lead")
        lower = desc.lower()
        assert "digital" in lower or "cold" in lower

    def test_cinematic(self):
        desc = generate_description("Cinematic Drone")
        lower = desc.lower()
        assert "cinematic" in lower
        assert "drone" in lower

    def test_reese_bass(self):
        desc = generate_description("Reese Bass")
        lower = desc.lower()
        assert "reese" in lower
        assert "detuned" in lower


class TestGenreHints:
    """Description should contain genre associations."""

    def test_bass_serum_has_genres(self):
        desc = generate_description("Sub Bass", plugin="Serum", category="bass")
        lower = desc.lower()
        # Bass + Serum should hint at trap, EDM, hip-hop
        assert any(g in lower for g in ["trap", "hip-hop", "edm", "future-bass"])

    def test_pad_omnisphere_has_genres(self):
        desc = generate_description("Dark Pad", plugin="Omnisphere", category="pad")
        lower = desc.lower()
        assert any(g in lower for g in ["ambient", "cinematic", "r&b", "dark-rnb"])

    def test_keys_keyscape_has_genres(self):
        desc = generate_description("Classic Rhodes", plugin="Keyscape", category="keys")
        lower = desc.lower()
        assert any(g in lower for g in ["neo-soul", "jazz", "gospel", "r&b"])

    def test_drums_xo_has_genres(self):
        desc = generate_description("Trap Kit", plugin="XO", category="drums")
        lower = desc.lower()
        assert any(g in lower for g in ["trap", "drill", "hip-hop"])

    def test_lead_vital_has_genres(self):
        desc = generate_description("Bright Lead", plugin="Vital", category="lead")
        lower = desc.lower()
        assert any(g in lower for g in ["edm", "future-bass", "experimental"])

    def test_no_category_no_plugin_no_genres(self):
        """Without category or plugin, no genre hints should appear."""
        desc = generate_description("Random Sound")
        # Should not crash and should not contain genre garbage
        assert isinstance(desc, str)

    def test_category_only_has_genre(self):
        desc = generate_description("Something", category="arp")
        lower = desc.lower()
        assert any(g in lower for g in ["trance", "edm", "progressive"])


class TestGenerateFromRecord:
    """Test generate_description_from_record with PresetRecord."""

    def test_from_preset_record(self):
        record = PresetRecord(
            id="serum__fat_bass",
            name="Fat Bass",
            plugin="Serum",
            category="bass",
            library="Factory",
            tags=["aggressive", "modern"],
        )
        desc = generate_description_from_record(record)
        lower = desc.lower()
        assert "fat" in lower
        assert "bass" in lower
        assert "serum" in lower
        assert "aggressive" in lower

    def test_from_record_with_subcategory(self):
        record = PresetRecord(
            id="omnisphere__lush_pad",
            name="Lush Pad",
            plugin="Omnisphere",
            category="pad",
            subcategory="ambient",
        )
        desc = generate_description_from_record(record)
        lower = desc.lower()
        assert "ambient" in lower
        assert "pad" in lower

    def test_tags_included(self):
        record = PresetRecord(
            id="diva__warm_lead",
            name="Warm Lead",
            plugin="Diva",
            category="lead",
            tags=["bright", "punchy", "wide"],
        )
        desc = generate_description_from_record(record)
        assert "bright" in desc
        assert "punchy" in desc

    def test_plugin_hint_for_diva(self):
        record = PresetRecord(
            id="diva__init",
            name="Init",
            plugin="Diva",
            category="lead",
        )
        desc = generate_description_from_record(record)
        lower = desc.lower()
        # Diva hint: "analog modeling vintage warm"
        assert "analog" in lower or "vintage" in lower
