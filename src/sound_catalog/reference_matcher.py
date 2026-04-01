"""Reference Sound Matching — analyze audio → describe → search presets.

Extracts sound characteristics from captured audio, generates a text
description, and searches the Sound Catalog for matching presets.
Uses existing audio analysis tools (spectrum, loudness, rhythm).
"""

from typing import Any

import numpy as np

from src.shared.logger import get_logger
from src.sound_catalog.db import SoundCatalogDB
from src.sound_catalog.search import search_sound

logger = get_logger(__name__)


def analyze_sound_character(
    audio: np.ndarray,
    sr: int = 44100,
) -> dict[str, float]:
    """Extract sound characteristics from audio buffer.

    Args:
        audio: Audio samples (mono or stereo).
        sr: Sample rate.

    Returns:
        Dict with keys:
        - brightness: 0.0 (dark) to 1.0 (bright)
        - warmth: 0.0 (cold/thin) to 1.0 (warm/full)
        - attack_speed: 0.0 (slow/pad-like) to 1.0 (fast/percussive)
        - energy: 0.0 (quiet) to 1.0 (loud/intense)
        - spectral_centroid: Hz value
        - harmonic_richness: 0.0 (pure/sine) to 1.0 (rich harmonics)
    """
    from src.audio_analysis.rhythm import detect_onsets
    from src.audio_analysis.spectrum import get_frequency_balance, get_spectral_features

    # Ensure mono
    if audio.ndim > 1:
        mono = np.mean(audio, axis=0) if audio.shape[0] <= 2 else np.mean(audio, axis=1)
    else:
        mono = audio

    mono = mono.astype(np.float64)
    if len(mono) == 0:
        return _empty_character()

    # Spectral features
    spectral = get_spectral_features(mono, sr)
    centroid = spectral.get("centroid_hz", 0.0)
    flatness = spectral.get("flatness", 0.0)
    _ = spectral.get("rolloff_hz", 0.0)  # reserved for future use

    # Frequency balance
    balance = get_frequency_balance(mono, sr)

    # Onset detection for attack speed
    onsets = detect_onsets(mono, sr)

    # RMS energy
    rms = float(np.sqrt(np.mean(mono ** 2)))

    # --- Derive characteristics ---

    # Brightness: based on spectral centroid (200Hz=0, 8000Hz=1)
    brightness = _clamp((centroid - 200) / 7800)

    # Warmth: inverse of brightness + low frequency content
    low_energy = balance.get("low", -60.0)
    low_mid_energy = balance.get("low_mid", -60.0)
    low_score = _clamp((max(low_energy, low_mid_energy) + 30) / 30)
    warmth = _clamp((1.0 - brightness) * 0.5 + low_score * 0.5)

    # Attack speed: based on onset count and onset sharpness
    if len(mono) > 0:
        duration = len(mono) / sr
        onset_rate = len(onsets) / max(duration, 0.1)
        # Also check amplitude envelope rise time
        envelope = np.abs(mono)
        # Simple attack: how quickly does it reach peak?
        peak_idx = int(np.argmax(envelope[:min(len(envelope), sr)]))  # within first second
        rise_time = peak_idx / sr if peak_idx > 0 else 0.0
        attack_from_rise = _clamp(1.0 - rise_time / 0.5)  # 0.5s rise = slow
        attack_from_onsets = _clamp(onset_rate / 8.0)  # 8 onsets/sec = fast
        attack_speed = attack_from_rise * 0.6 + attack_from_onsets * 0.4
    else:
        attack_speed = 0.0

    # Energy: based on RMS (0.001=quiet, 0.3=loud)
    energy = _clamp(rms / 0.3)

    # Harmonic richness: inverse of spectral flatness (flat=noise, tonal=harmonics)
    # Also factor in bandwidth
    bandwidth = spectral.get("bandwidth_hz", 0.0)
    richness_from_flatness = _clamp(1.0 - flatness)
    richness_from_bandwidth = _clamp(bandwidth / 5000)
    harmonic_richness = richness_from_flatness * 0.6 + richness_from_bandwidth * 0.4

    return {
        "brightness": round(brightness, 3),
        "warmth": round(warmth, 3),
        "attack_speed": round(attack_speed, 3),
        "energy": round(energy, 3),
        "spectral_centroid": round(centroid, 1),
        "harmonic_richness": round(harmonic_richness, 3),
    }


def describe_sound_from_audio(
    character: dict[str, float],
) -> str:
    """Convert sound characteristics to text description for semantic search.

    Rule-based (no API calls). Maps numeric values to descriptive keywords.

    Args:
        character: Output from analyze_sound_character().

    Returns:
        Text description suitable for ChromaDB search query.
    """
    parts: list[str] = []

    brightness = character.get("brightness", 0.5)
    warmth = character.get("warmth", 0.5)
    attack = character.get("attack_speed", 0.5)
    energy = character.get("energy", 0.5)
    richness = character.get("harmonic_richness", 0.5)

    # Brightness descriptors (EN + RU)
    if brightness < 0.25:
        parts.append("dark deep тёмный глубокий")
    elif brightness < 0.45:
        parts.append("warm mellow тёплый мягкий")
    elif brightness > 0.75:
        parts.append("bright shimmering crisp яркий искрящийся чёткий")
    elif brightness > 0.55:
        parts.append("present clear чистый ясный")

    # Warmth descriptors (EN + RU)
    if warmth > 0.7:
        parts.append("warm full-bodied rich low-end тёплый полнотелый насыщенный")
    elif warmth > 0.5:
        parts.append("warm тёплый")
    elif warmth < 0.3:
        parts.append("thin cold digital тонкий холодный цифровой")

    # Attack descriptors → category hint (EN + RU)
    if attack < 0.2:
        parts.append("slow evolving atmospheric pad sustained медленный атмосферный пэд")
    elif attack < 0.4:
        parts.append("smooth gradual pad плавный пэд")
    elif attack > 0.8:
        parts.append("percussive sharp transient pluck stab перкуссивный резкий щипок")
    elif attack > 0.6:
        parts.append("punchy quick attack быстрая атака")

    # Energy descriptors (EN + RU)
    if energy > 0.7:
        parts.append("loud powerful intense aggressive громкий мощный агрессивный")
    elif energy > 0.4:
        parts.append("moderate presence умеренный")
    elif energy < 0.15:
        parts.append("soft subtle quiet ambient тихий мягкий эмбиент")
    else:
        parts.append("gentle нежный")

    # Harmonic richness (EN + RU)
    if richness > 0.7:
        parts.append("rich harmonics complex texture богатые гармоники сложная текстура")
    elif richness > 0.5:
        parts.append("harmonically rich гармонически богатый")
    elif richness < 0.3:
        parts.append("pure clean simple sine-like чистый простой синусоидальный")

    # Infer likely category (EN + RU)
    category_hint = _infer_category(character)
    if category_hint:
        parts.append(category_hint)
        ru_hint = _CATEGORY_RU.get(category_hint, "")
        if ru_hint:
            parts.append(ru_hint)

    return ", ".join(parts)


def match_sound_from_reference(
    audio: np.ndarray,
    sr: int = 44100,
    db: SoundCatalogDB | None = None,
    n_results: int = 5,
    category: str | None = None,
) -> dict[str, Any]:
    """Full pipeline: analyze audio → describe → search Sound Catalog.

    Args:
        audio: Captured audio buffer.
        sr: Sample rate.
        db: SoundCatalogDB instance.
        n_results: Number of preset matches to return.
        category: Optional category filter.

    Returns:
        Dict with:
        - character: sound characteristics dict
        - description: generated text description
        - matches: list of matching presets from Sound Catalog
    """
    # 1. Analyze
    character = analyze_sound_character(audio, sr)

    # 2. Describe
    description = describe_sound_from_audio(character)

    # 3. Infer category if not provided
    if not category:
        category = _infer_category(character) or None

    # 4. Search
    matches = search_sound(
        description,
        db=db,
        category=category,
        n_results=n_results,
    )

    return {
        "character": character,
        "description": description,
        "category": category,
        "matches": matches,
    }


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------


_CATEGORY_RU: dict[str, str] = {
    "pad": "пэд атмосфера",
    "bass": "бас низкие",
    "drums": "ударные ритм",
    "lead": "лид мелодия соло",
    "keys": "клавиши пиано",
}


def _clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, v))


def _empty_character() -> dict[str, float]:
    return {
        "brightness": 0.0,
        "warmth": 0.0,
        "attack_speed": 0.0,
        "energy": 0.0,
        "spectral_centroid": 0.0,
        "harmonic_richness": 0.0,
    }


def _infer_category(character: dict[str, float]) -> str:
    """Infer likely sound category from characteristics."""
    attack = character.get("attack_speed", 0.5)
    brightness = character.get("brightness", 0.5)
    warmth = character.get("warmth", 0.5)
    energy = character.get("energy", 0.5)

    # Pad-like: slow attack, atmospheric
    if attack < 0.3 and energy < 0.6:
        return "pad"

    # Bass-like: warm, low brightness, moderate energy
    if brightness < 0.3 and warmth > 0.6:
        return "bass"

    # Drums: fast attack, high energy
    if attack > 0.7 and energy > 0.5:
        return "drums"

    # Lead: bright, moderate-fast attack
    if brightness > 0.5 and attack > 0.4:
        return "lead"

    # Keys: moderate everything
    if 0.3 < attack < 0.7 and 0.3 < brightness < 0.7:
        return "keys"

    return ""
