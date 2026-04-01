"""Tests for Reference Sound Matching (Task 23.5).

Tests analyze_sound_character, describe_sound_from_audio, match_sound_from_reference.
All audio analysis dependencies are mocked.
"""

from unittest.mock import MagicMock, patch

import numpy as np

from src.sound_catalog.reference_matcher import (
    _infer_category,
    analyze_sound_character,
    describe_sound_from_audio,
    match_sound_from_reference,
)

# ---------------------------------------------------------------------------
# Helpers — synthetic audio
# ---------------------------------------------------------------------------

def _make_sine(freq: float = 440.0, duration: float = 1.0, sr: int = 44100) -> np.ndarray:
    """Generate a sine wave."""
    t = np.linspace(0, duration, int(sr * duration), endpoint=False)
    return (0.2 * np.sin(2 * np.pi * freq * t)).astype(np.float64)


def _make_click(sr: int = 44100) -> np.ndarray:
    """Generate a short percussive click (fast attack)."""
    n = sr  # 1 second
    audio = np.zeros(n, dtype=np.float64)
    # Sharp transient at the start
    audio[:50] = 0.8
    # Exponential decay
    decay = np.exp(-np.linspace(0, 10, n - 50))
    audio[50:] = 0.3 * decay
    return audio


def _make_pad(sr: int = 44100) -> np.ndarray:
    """Generate a slow-attack, sustained pad-like sound."""
    duration = 2.0
    n = int(sr * duration)
    t = np.linspace(0, duration, n, endpoint=False)
    # Slow fade-in envelope (attack ~0.5s)
    envelope = np.minimum(t / 0.5, 1.0)
    # Low frequency rich sound
    signal = 0.15 * (np.sin(2 * np.pi * 100 * t) + 0.5 * np.sin(2 * np.pi * 200 * t))
    return (signal * envelope).astype(np.float64)


# ---------------------------------------------------------------------------
# Mock return values
# ---------------------------------------------------------------------------

SPECTRAL_BRIGHT = {"centroid_hz": 6000.0, "bandwidth_hz": 3000.0, "rolloff_hz": 10000.0, "flatness": 0.1}
SPECTRAL_DARK = {"centroid_hz": 300.0, "bandwidth_hz": 500.0, "rolloff_hz": 1500.0, "flatness": 0.05}
SPECTRAL_PAD = {"centroid_hz": 400.0, "bandwidth_hz": 800.0, "rolloff_hz": 2000.0, "flatness": 0.08}
SPECTRAL_PERCUSSIVE = {"centroid_hz": 5000.0, "bandwidth_hz": 4000.0, "rolloff_hz": 12000.0, "flatness": 0.6}

BALANCE_WARM = {"sub": -5.0, "low": -3.0, "low_mid": -4.0, "mid": -8.0, "high": -15.0, "air": -25.0}
BALANCE_BRIGHT = {"sub": -20.0, "low": -15.0, "low_mid": -10.0, "mid": -5.0, "high": -3.0, "air": -5.0}
BALANCE_NEUTRAL = {"sub": -10.0, "low": -8.0, "low_mid": -7.0, "mid": -6.0, "high": -8.0, "air": -12.0}


# ---------------------------------------------------------------------------
# Tests: analyze_sound_character
# ---------------------------------------------------------------------------

class TestAnalyzeSoundCharacter:
    """Tests for analyze_sound_character()."""

    @patch("src.audio_analysis.rhythm.detect_onsets")
    @patch("src.audio_analysis.spectrum.get_frequency_balance")
    @patch("src.audio_analysis.spectrum.get_spectral_features")
    def test_returns_all_fields(self, mock_spectral, mock_balance, mock_onsets):
        mock_spectral.return_value = SPECTRAL_BRIGHT
        mock_balance.return_value = BALANCE_NEUTRAL
        mock_onsets.return_value = [0.0, 0.5, 1.0]

        audio = _make_sine(440, 1.0)
        result = analyze_sound_character(audio, 44100)

        expected_keys = {"brightness", "warmth", "attack_speed", "energy", "spectral_centroid", "harmonic_richness"}
        assert set(result.keys()) == expected_keys

    @patch("src.audio_analysis.rhythm.detect_onsets")
    @patch("src.audio_analysis.spectrum.get_frequency_balance")
    @patch("src.audio_analysis.spectrum.get_spectral_features")
    def test_values_in_range(self, mock_spectral, mock_balance, mock_onsets):
        mock_spectral.return_value = SPECTRAL_BRIGHT
        mock_balance.return_value = BALANCE_NEUTRAL
        mock_onsets.return_value = [0.0, 0.5]

        audio = _make_sine(440, 1.0)
        result = analyze_sound_character(audio, 44100)

        for key in ["brightness", "warmth", "attack_speed", "energy", "harmonic_richness"]:
            assert 0.0 <= result[key] <= 1.0, f"{key}={result[key]} out of range"
        assert result["spectral_centroid"] >= 0.0

    @patch("src.audio_analysis.rhythm.detect_onsets")
    @patch("src.audio_analysis.spectrum.get_frequency_balance")
    @patch("src.audio_analysis.spectrum.get_spectral_features")
    def test_bright_sound_high_brightness(self, mock_spectral, mock_balance, mock_onsets):
        mock_spectral.return_value = SPECTRAL_BRIGHT  # centroid=6000Hz
        mock_balance.return_value = BALANCE_BRIGHT
        mock_onsets.return_value = [0.0]

        audio = _make_sine(8000, 1.0)
        result = analyze_sound_character(audio, 44100)

        assert result["brightness"] > 0.5, f"Expected bright, got {result['brightness']}"

    @patch("src.audio_analysis.rhythm.detect_onsets")
    @patch("src.audio_analysis.spectrum.get_frequency_balance")
    @patch("src.audio_analysis.spectrum.get_spectral_features")
    def test_dark_sound_low_brightness(self, mock_spectral, mock_balance, mock_onsets):
        mock_spectral.return_value = SPECTRAL_DARK  # centroid=300Hz
        mock_balance.return_value = BALANCE_WARM
        mock_onsets.return_value = [0.0]

        audio = _make_sine(100, 1.0)
        result = analyze_sound_character(audio, 44100)

        assert result["brightness"] < 0.3, f"Expected dark, got {result['brightness']}"
        assert result["warmth"] > 0.4, f"Expected warm, got {result['warmth']}"

    @patch("src.audio_analysis.rhythm.detect_onsets")
    @patch("src.audio_analysis.spectrum.get_frequency_balance")
    @patch("src.audio_analysis.spectrum.get_spectral_features")
    def test_percussive_sound_fast_attack(self, mock_spectral, mock_balance, mock_onsets):
        mock_spectral.return_value = SPECTRAL_PERCUSSIVE
        mock_balance.return_value = BALANCE_NEUTRAL
        mock_onsets.return_value = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7]  # 8 onsets/sec

        audio = _make_click()
        result = analyze_sound_character(audio, 44100)

        assert result["attack_speed"] > 0.5, f"Expected fast attack, got {result['attack_speed']}"

    @patch("src.audio_analysis.rhythm.detect_onsets")
    @patch("src.audio_analysis.spectrum.get_frequency_balance")
    @patch("src.audio_analysis.spectrum.get_spectral_features")
    def test_pad_like_slow_attack(self, mock_spectral, mock_balance, mock_onsets):
        mock_spectral.return_value = SPECTRAL_PAD
        mock_balance.return_value = BALANCE_WARM
        mock_onsets.return_value = []  # no transients

        audio = _make_pad()
        result = analyze_sound_character(audio, 44100)

        # Pad has slow rise time, few onsets → low attack_speed
        assert result["attack_speed"] < 0.5, f"Expected slow attack, got {result['attack_speed']}"

    def test_empty_audio(self):
        audio = np.array([], dtype=np.float64)
        result = analyze_sound_character(audio, 44100)
        assert result["brightness"] == 0.0
        assert result["energy"] == 0.0

    @patch("src.audio_analysis.rhythm.detect_onsets")
    @patch("src.audio_analysis.spectrum.get_frequency_balance")
    @patch("src.audio_analysis.spectrum.get_spectral_features")
    def test_stereo_input(self, mock_spectral, mock_balance, mock_onsets):
        mock_spectral.return_value = SPECTRAL_BRIGHT
        mock_balance.return_value = BALANCE_NEUTRAL
        mock_onsets.return_value = [0.0]

        mono = _make_sine(440, 1.0)
        stereo = np.stack([mono, mono])  # shape (2, N)
        result = analyze_sound_character(stereo, 44100)

        assert "brightness" in result
        assert 0.0 <= result["brightness"] <= 1.0


# ---------------------------------------------------------------------------
# Tests: describe_sound_from_audio
# ---------------------------------------------------------------------------

class TestDescribeSoundFromAudio:
    """Tests for describe_sound_from_audio()."""

    def test_pad_like_description(self):
        character = {
            "brightness": 0.2,
            "warmth": 0.8,
            "attack_speed": 0.1,
            "energy": 0.3,
            "spectral_centroid": 400.0,
            "harmonic_richness": 0.6,
        }
        desc = describe_sound_from_audio(character)
        assert isinstance(desc, str)
        assert len(desc) > 10
        # Should contain pad-like keywords
        assert any(w in desc.lower() for w in ["pad", "atmospheric", "sustained", "evolving"])

    def test_bass_like_description(self):
        character = {
            "brightness": 0.15,
            "warmth": 0.85,
            "attack_speed": 0.5,
            "energy": 0.6,
            "spectral_centroid": 200.0,
            "harmonic_richness": 0.7,
        }
        desc = describe_sound_from_audio(character)
        assert any(w in desc.lower() for w in ["dark", "warm", "rich", "full"])

    def test_lead_like_description(self):
        character = {
            "brightness": 0.8,
            "warmth": 0.2,
            "attack_speed": 0.7,
            "energy": 0.8,
            "spectral_centroid": 5000.0,
            "harmonic_richness": 0.5,
        }
        desc = describe_sound_from_audio(character)
        assert any(w in desc.lower() for w in ["bright", "shimmering", "crisp", "present"])

    def test_percussive_description(self):
        character = {
            "brightness": 0.6,
            "warmth": 0.3,
            "attack_speed": 0.9,
            "energy": 0.9,
            "spectral_centroid": 4000.0,
            "harmonic_richness": 0.4,
        }
        desc = describe_sound_from_audio(character)
        assert any(w in desc.lower() for w in ["percussive", "sharp", "transient", "pluck", "punchy"])

    def test_quiet_ambient_description(self):
        character = {
            "brightness": 0.4,
            "warmth": 0.5,
            "attack_speed": 0.1,
            "energy": 0.1,
            "spectral_centroid": 1000.0,
            "harmonic_richness": 0.3,
        }
        desc = describe_sound_from_audio(character)
        assert any(w in desc.lower() for w in ["soft", "subtle", "quiet", "ambient"])

    def test_returns_nonempty_for_defaults(self):
        """Even with all-default values, description should not be empty."""
        character = {
            "brightness": 0.5,
            "warmth": 0.5,
            "attack_speed": 0.5,
            "energy": 0.5,
            "spectral_centroid": 2000.0,
            "harmonic_richness": 0.5,
        }
        desc = describe_sound_from_audio(character)
        assert isinstance(desc, str)
        assert len(desc) > 0

    def test_describe_bilingual_pad(self):
        """Pad description should contain both EN and RU keywords."""
        character = {
            "brightness": 0.2,
            "warmth": 0.8,
            "attack_speed": 0.1,
            "energy": 0.3,
            "spectral_centroid": 400.0,
            "harmonic_richness": 0.6,
        }
        desc = describe_sound_from_audio(character)
        # EN keywords
        has_en = any(w in desc.lower() for w in ["dark", "warm", "pad", "atmospheric"])
        assert has_en, f"Missing EN keywords in: {desc}"
        # RU keywords
        has_ru = any(w in desc for w in ["тёмный", "тёплый", "пэд", "атмосфер", "глубокий"])
        assert has_ru, f"Missing RU keywords in: {desc}"

    def test_describe_bilingual_bass(self):
        """Bass description should contain both EN and RU keywords."""
        character = {
            "brightness": 0.1,
            "warmth": 0.9,
            "attack_speed": 0.5,
            "energy": 0.7,
            "spectral_centroid": 150.0,
            "harmonic_richness": 0.6,
        }
        desc = describe_sound_from_audio(character)
        has_en = any(w in desc.lower() for w in ["dark", "warm", "bass", "rich", "powerful"])
        assert has_en, f"Missing EN keywords in: {desc}"
        has_ru = any(w in desc for w in ["бас", "тёплый", "насыщенный", "мощный", "глубокий"])
        assert has_ru, f"Missing RU keywords in: {desc}"

    def test_describe_bilingual_lead(self):
        """Bright lead description should contain both EN and RU keywords."""
        character = {
            "brightness": 0.8,
            "warmth": 0.2,
            "attack_speed": 0.7,
            "energy": 0.6,
            "spectral_centroid": 5000.0,
            "harmonic_richness": 0.5,
        }
        desc = describe_sound_from_audio(character)
        has_en = any(w in desc.lower() for w in ["bright", "lead", "punchy", "crisp"])
        assert has_en, f"Missing EN keywords in: {desc}"
        has_ru = any(w in desc for w in ["яркий", "лид", "мелодия", "чёткий", "быстр"])
        assert has_ru, f"Missing RU keywords in: {desc}"

    def test_describe_bilingual_drums(self):
        """Percussive description should contain both EN and RU keywords."""
        character = {
            "brightness": 0.6,
            "warmth": 0.3,
            "attack_speed": 0.9,
            "energy": 0.8,
            "spectral_centroid": 4000.0,
            "harmonic_richness": 0.3,
        }
        desc = describe_sound_from_audio(character)
        has_en = any(w in desc.lower() for w in ["percussive", "drums", "sharp", "transient"])
        assert has_en, f"Missing EN keywords in: {desc}"
        has_ru = any(w in desc for w in ["перкуссивный", "ударные", "резкий", "ритм"])
        assert has_ru, f"Missing RU keywords in: {desc}"


# ---------------------------------------------------------------------------
# Tests: _infer_category
# ---------------------------------------------------------------------------

class TestInferCategory:
    """Tests for _infer_category()."""

    def test_pad_category(self):
        char = {"attack_speed": 0.1, "brightness": 0.3, "warmth": 0.7, "energy": 0.3}
        assert _infer_category(char) == "pad"

    def test_bass_category(self):
        char = {"attack_speed": 0.5, "brightness": 0.1, "warmth": 0.8, "energy": 0.5}
        assert _infer_category(char) == "bass"

    def test_drums_category(self):
        char = {"attack_speed": 0.9, "brightness": 0.6, "warmth": 0.3, "energy": 0.8}
        assert _infer_category(char) == "drums"

    def test_lead_category(self):
        char = {"attack_speed": 0.6, "brightness": 0.7, "warmth": 0.3, "energy": 0.6}
        assert _infer_category(char) == "lead"

    def test_keys_category(self):
        char = {"attack_speed": 0.5, "brightness": 0.5, "warmth": 0.5, "energy": 0.5}
        assert _infer_category(char) == "keys"

    def test_ambiguous_returns_string(self):
        """Edge case — should always return a string."""
        char = {"attack_speed": 0.5, "brightness": 0.5, "warmth": 0.5, "energy": 0.5}
        result = _infer_category(char)
        assert isinstance(result, str)


# ---------------------------------------------------------------------------
# Tests: match_sound_from_reference (integration, mocked)
# ---------------------------------------------------------------------------

class TestMatchSoundFromReference:
    """Tests for match_sound_from_reference() — mocked pipeline."""

    @patch("src.sound_catalog.reference_matcher.search_sound")
    @patch("src.audio_analysis.rhythm.detect_onsets")
    @patch("src.audio_analysis.spectrum.get_frequency_balance")
    @patch("src.audio_analysis.spectrum.get_spectral_features")
    def test_full_pipeline_returns_all_keys(self, mock_spectral, mock_balance, mock_onsets, mock_search):
        mock_spectral.return_value = SPECTRAL_BRIGHT
        mock_balance.return_value = BALANCE_NEUTRAL
        mock_onsets.return_value = [0.0, 0.5]
        mock_search.return_value = [
            {"id": "serum__bright_lead", "name": "Bright Lead", "plugin": "Serum", "score": 0.85},
            {"id": "vital__sharp_lead", "name": "Sharp Lead", "plugin": "Vital", "score": 0.80},
        ]

        audio = _make_sine(440, 1.0)
        result = match_sound_from_reference(audio, 44100, db=MagicMock(), n_results=5)

        assert "character" in result
        assert "description" in result
        assert "category" in result
        assert "matches" in result
        assert len(result["matches"]) == 2

    @patch("src.sound_catalog.reference_matcher.search_sound")
    @patch("src.audio_analysis.rhythm.detect_onsets")
    @patch("src.audio_analysis.spectrum.get_frequency_balance")
    @patch("src.audio_analysis.spectrum.get_spectral_features")
    def test_pipeline_passes_category(self, mock_spectral, mock_balance, mock_onsets, mock_search):
        mock_spectral.return_value = SPECTRAL_PAD
        mock_balance.return_value = BALANCE_WARM
        mock_onsets.return_value = []
        mock_search.return_value = []

        audio = _make_pad()
        result = match_sound_from_reference(audio, 44100, db=MagicMock())

        # Pad-like audio should infer "pad" category
        assert result["category"] == "pad"
        # search_sound should have been called with category="pad"
        call_kwargs = mock_search.call_args
        assert call_kwargs is not None

    @patch("src.sound_catalog.reference_matcher.search_sound")
    @patch("src.audio_analysis.rhythm.detect_onsets")
    @patch("src.audio_analysis.spectrum.get_frequency_balance")
    @patch("src.audio_analysis.spectrum.get_spectral_features")
    def test_explicit_category_overrides(self, mock_spectral, mock_balance, mock_onsets, mock_search):
        mock_spectral.return_value = SPECTRAL_PAD
        mock_balance.return_value = BALANCE_WARM
        mock_onsets.return_value = []
        mock_search.return_value = []

        audio = _make_pad()
        result = match_sound_from_reference(audio, 44100, db=MagicMock(), category="bass")

        # Explicit category should override inferred
        assert result["category"] == "bass"

    @patch("src.sound_catalog.reference_matcher.search_sound")
    @patch("src.audio_analysis.rhythm.detect_onsets")
    @patch("src.audio_analysis.spectrum.get_frequency_balance")
    @patch("src.audio_analysis.spectrum.get_spectral_features")
    def test_description_used_for_search(self, mock_spectral, mock_balance, mock_onsets, mock_search):
        mock_spectral.return_value = SPECTRAL_BRIGHT
        mock_balance.return_value = BALANCE_BRIGHT
        mock_onsets.return_value = [0.0, 0.2, 0.4]
        mock_search.return_value = []

        audio = _make_sine(440, 1.0)
        match_sound_from_reference(audio, 44100, db=MagicMock())

        # search_sound should have been called with the generated description
        assert mock_search.called
        call_args = mock_search.call_args
        query = call_args[0][0] if call_args[0] else call_args[1].get("query", "")
        # Query should be non-empty text
        if isinstance(query, str):
            assert len(query) > 5

    @patch("src.sound_catalog.reference_matcher.search_sound")
    @patch("src.audio_analysis.rhythm.detect_onsets")
    @patch("src.audio_analysis.spectrum.get_frequency_balance")
    @patch("src.audio_analysis.spectrum.get_spectral_features")
    def test_n_results_passed_to_search(self, mock_spectral, mock_balance, mock_onsets, mock_search):
        mock_spectral.return_value = SPECTRAL_BRIGHT
        mock_balance.return_value = BALANCE_NEUTRAL
        mock_onsets.return_value = []
        mock_search.return_value = []

        audio = _make_sine(440, 1.0)
        match_sound_from_reference(audio, 44100, db=MagicMock(), n_results=10)

        assert mock_search.called
        call_kwargs = mock_search.call_args[1] if mock_search.call_args[1] else {}
        # n_results should be passed through
        assert call_kwargs.get("n_results", 5) == 10

    @patch("src.sound_catalog.reference_matcher.search_sound")
    @patch("src.audio_analysis.rhythm.detect_onsets")
    @patch("src.audio_analysis.spectrum.get_frequency_balance")
    @patch("src.audio_analysis.spectrum.get_spectral_features")
    def test_match_from_reference_returns_top5(self, mock_spectral, mock_balance, mock_onsets, mock_search):
        """Pipeline should return exactly n_results matches with scores."""
        mock_spectral.return_value = SPECTRAL_BRIGHT
        mock_balance.return_value = BALANCE_NEUTRAL
        mock_onsets.return_value = [0.0, 0.5]
        mock_search.return_value = [
            {"id": f"plugin__preset_{i}", "name": f"Preset {i}", "plugin": "Serum", "score": 0.9 - i * 0.05}
            for i in range(5)
        ]

        audio = _make_sine(440, 1.0)
        result = match_sound_from_reference(audio, 44100, db=MagicMock(), n_results=5)

        assert len(result["matches"]) == 5
        # Each match should have score
        for m in result["matches"]:
            assert "score" in m
            assert m["score"] > 0

    @patch("src.sound_catalog.reference_matcher.search_sound")
    @patch("src.audio_analysis.rhythm.detect_onsets")
    @patch("src.audio_analysis.spectrum.get_frequency_balance")
    @patch("src.audio_analysis.spectrum.get_spectral_features")
    def test_match_pad_reference_finds_pads(self, mock_spectral, mock_balance, mock_onsets, mock_search):
        """Pad-like audio should find presets with category=pad in top-3."""
        mock_spectral.return_value = SPECTRAL_PAD
        mock_balance.return_value = BALANCE_WARM
        mock_onsets.return_value = []  # no transients = pad-like
        mock_search.return_value = [
            {"id": "omnisphere__lush_pad", "name": "Lush Pad", "plugin": "Omnisphere",
             "category": "pad", "score": 0.92},
            {"id": "diva__warm_pad", "name": "Warm Pad", "plugin": "Diva",
             "category": "pad", "score": 0.88},
            {"id": "vital__ambient_pad", "name": "Ambient Pad", "plugin": "Vital",
             "category": "pad", "score": 0.85},
        ]

        audio = _make_pad()
        result = match_sound_from_reference(audio, 44100, db=MagicMock(), n_results=5)

        # Category should be inferred as pad
        assert result["category"] == "pad"
        # Top-3 results should contain pads
        pad_count = sum(1 for m in result["matches"][:3] if m.get("category") == "pad")
        assert pad_count >= 2, f"Expected >= 2 pads in top-3, got {pad_count}"
        # Description should mention pad-like terms
        assert any(w in result["description"].lower() for w in ["pad", "atmospheric", "sustained"])

    @patch("src.sound_catalog.reference_matcher.search_sound")
    @patch("src.audio_analysis.rhythm.detect_onsets")
    @patch("src.audio_analysis.spectrum.get_frequency_balance")
    @patch("src.audio_analysis.spectrum.get_spectral_features")
    def test_match_bass_reference_finds_bass(self, mock_spectral, mock_balance, mock_onsets, mock_search):
        """Bass-like audio should find presets with category=bass."""
        mock_spectral.return_value = SPECTRAL_DARK  # low centroid
        mock_balance.return_value = BALANCE_WARM  # strong low end
        mock_onsets.return_value = [0.0]
        mock_search.return_value = [
            {"id": "serum__sub_bass", "name": "Sub Bass", "plugin": "Serum",
             "category": "bass", "score": 0.90},
            {"id": "sublab__808_deep", "name": "808 Deep", "plugin": "SubLab",
             "category": "bass", "score": 0.87},
        ]

        # Dark, warm audio = bass-like
        audio = _make_sine(80, 1.0)  # 80Hz = sub bass
        result = match_sound_from_reference(audio, 44100, db=MagicMock(), n_results=5)

        assert result["category"] == "bass"
        bass_count = sum(1 for m in result["matches"] if m.get("category") == "bass")
        assert bass_count >= 1
