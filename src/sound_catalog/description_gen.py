"""Description Generator — rule-based rich descriptions for presets.

Converts preset name + category + plugin + tags into rich text descriptions
optimized for embedding quality. Bilingual (EN + RU keywords).
No API calls — fully deterministic.
"""

from __future__ import annotations

import re

from src.shared.logger import get_logger

logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# Category descriptors (EN + RU keywords for bilingual embeddings)
# ---------------------------------------------------------------------------

CATEGORY_DESCRIPTORS: dict[str, str] = {
    "bass": "bass sub low-end low frequency deep бас низкие",
    "pad": "pad atmosphere ambient sustained evolving texture пэд атмосфера",
    "lead": "lead melody solo synth лид мелодия соло",
    "keys": "keys piano organ rhodes electric piano клавиши пиано орган",
    "drums": "drums percussion beat rhythm kick snare hi-hat ударные ритм",
    "arp": "arpeggio sequence pattern rhythmic арпеджио секвенция",
    "fx": "effect sound design noise texture sweep riser эффект звуковой дизайн",
    "vocal": "vocal voice choir vox вокал голос хор",
    "pluck": "pluck stab short attack щипок стаб",
    "strings": "strings orchestral ensemble струнные оркестр",
    "brass": "brass horn trumpet медные духовые",
}

# ---------------------------------------------------------------------------
# Plugin character hints
# ---------------------------------------------------------------------------

PLUGIN_HINTS: dict[str, str] = {
    "omnisphere": "Spectrasonics synthesizer rich cinematic deep",
    "serum": "Xfer wavetable synthesis modern precise",
    "vital": "wavetable synthesizer free open-source",
    "diva": "u-he analog modeling vintage warm",
    "hive": "u-he wavetable fast lightweight",
    "zebra": "u-he modular synthesis complex",
    "repro": "u-he Prophet analog classic",
    "ace": "u-he subtractive synthesis",
    "keyscape": "Spectrasonics keyboard acoustic piano rhodes wurlitzer",
    "trilian": "Spectrasonics bass acoustic electric upright",
    "kontakt": "Native Instruments sampler orchestral",
    "massive": "Native Instruments wavetable aggressive",
    "fm8": "Native Instruments FM synthesis metallic bell",
    "reaktor": "Native Instruments modular synthesis experimental",
    "pigments": "Arturia wavetable granular modern",
    "analog lab": "Arturia presets vintage emulation",
    "mini v": "Arturia Minimoog emulation classic mono bass lead",
    "jup-8 v": "Arturia Jupiter-8 emulation vintage pad",
    "cs-80 v": "Arturia CS-80 emulation cinematic pad",
    "prophet v": "Arturia Prophet emulation vintage poly",
    "dx7 v": "Arturia DX7 FM synthesis electric piano bell",
    "cz v": "Arturia Casio CZ phase distortion",
    "jun-6 v": "Arturia Juno-6 emulation vintage chorus",
    "sem v": "Arturia Oberheim SEM emulation",
    "matrix-12 v": "Arturia Matrix-12 emulation",
    "vocoder v": "Arturia vocoder robotic vocal",
    "sublab": "FAW SubLab sub bass 808",
    "xo": "XLN Audio drum sample browser",
    "addictive drums": "XLN Audio drum kit realistic",
    "addictive keys": "XLN Audio keyboard realistic",
    "spire": "Reveal Sound supersonic synthesizer trance",
    "sylenth1": "LennarDigital virtual analog classic",
    "phaseplant": "Kilohearts modular synthesis creative",
    "surge": "open-source hybrid synthesizer",
}

# ---------------------------------------------------------------------------
# Name keyword extraction
# ---------------------------------------------------------------------------

# Patterns in preset names that hint at sound character
NAME_HINTS: dict[str, str] = {
    r"\bsaw\b": "sawtooth bright cutting",
    r"\bsquare\b": "square hollow",
    r"\bsine\b": "sine pure clean simple",
    r"\btri(angle)?\b": "triangle soft",
    r"\bfm\b": "FM synthesis metallic bell",
    r"\bwt\b": "wavetable morphing",
    r"\banalog\b": "analog warm vintage",
    r"\bdigital\b": "digital clean precise",
    r"\bvintage\b": "vintage retro classic warm",
    r"\bmodern\b": "modern contemporary clean",
    r"\bdark\b": "dark moody deep",
    r"\bbright\b": "bright shimmering airy",
    r"\bwarm\b": "warm full rich",
    r"\bcold\b": "cold icy digital thin",
    r"\bfat\b": "fat thick detuned",
    r"\bthin\b": "thin narrow delicate",
    r"\bwide\b": "wide stereo spacious",
    r"\bdeep\b": "deep low sub",
    r"\bsoft\b": "soft gentle quiet",
    r"\bhard\b": "hard aggressive punchy",
    r"\bsmooth\b": "smooth flowing legato",
    r"\bsharp\b": "sharp transient attack",
    r"\bpluck\b": "pluck short staccato",
    r"\bstab\b": "stab short punchy",
    r"\bdrone\b": "drone sustained continuous evolving",
    r"\bchoir\b": "choir vocal ensemble",
    r"\bbell\b": "bell metallic resonant",
    r"\bglass\b": "glass crystal clear",
    r"\bnoise\b": "noise texture noisy",
    r"\bdist(orted)?\b": "distorted gritty aggressive",
    r"\bclean\b": "clean pristine pure",
    r"\blush\b": "lush thick layered",
    r"\betherea?l?\b": "ethereal floaty airy",
    r"\batmos(phere|pheric)?\b": "atmospheric ambient evolving",
    r"\bcine(matic)?\b": "cinematic epic movie score",
    r"\bchip\b": "chiptune 8-bit retro",
    r"\b808\b": "808 trap sub bass boomy",
    r"\bsub\b": "sub low deep rumble",
    r"\breese\b": "reese bass detuned saw dnb",
    r"\bhoover\b": "hoover rave classic detuned",
}

# ---------------------------------------------------------------------------
# Genre associations — category + plugin → likely genres
# ---------------------------------------------------------------------------

CATEGORY_GENRE_HINTS: dict[str, str] = {
    "bass": "trap hip-hop R&B EDM",
    "pad": "ambient cinematic R&B chillout downtempo",
    "lead": "EDM trance pop progressive",
    "keys": "neo-soul jazz R&B pop gospel",
    "drums": "trap drill hip-hop house EDM",
    "arp": "trance EDM progressive techno",
    "fx": "cinematic sound-design ambient experimental",
    "vocal": "pop R&B future-bass",
    "pluck": "future-bass tropical EDM",
    "strings": "cinematic orchestral film-score",
    "brass": "jazz funk soul orchestral",
}

PLUGIN_GENRE_HINTS: dict[str, str] = {
    "omnisphere": "cinematic ambient R&B dark-rnb",
    "serum": "future-bass dubstep trap EDM",
    "vital": "future-bass EDM experimental",
    "diva": "retro synthwave italo-disco analog",
    "hive": "EDM trance house techno",
    "keyscape": "neo-soul jazz gospel R&B",
    "sublab": "trap hip-hop 808",
    "xo": "trap drill hip-hop boom-bap",
    "spire": "trance progressive uplifting",
    "sylenth1": "trance house EDM classic",
    "massive": "dubstep bass-music DnB",
    "pigments": "experimental ambient sound-design",
    "fm8": "FM retro 80s synthpop",
}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def generate_description(
    name: str,
    plugin: str = "",
    category: str = "",
    subcategory: str = "",
    tags: list[str] | None = None,
    library: str = "",
) -> str:
    """Generate a rich text description for a preset.

    Combines name analysis, category descriptors, plugin hints, and tags
    into a single text optimized for semantic embedding.

    Args:
        name: Preset name (e.g. "Lush Dark Pad").
        plugin: Plugin name (e.g. "Omnisphere").
        category: Category (e.g. "pad", "bass").
        subcategory: Subcategory (e.g. "ambient", "analog").
        tags: Extra tags/characters from NKS or other sources.
        library: Library/bank name.

    Returns:
        Rich text description string.
    """
    parts: list[str] = []

    # 1. Preset name (always first)
    parts.append(name)

    # 2. Plugin name + hint
    if plugin:
        parts.append(plugin)
        plugin_hint = _get_plugin_hint(plugin)
        if plugin_hint:
            parts.append(plugin_hint)

    # 3. Category descriptors (EN + RU)
    if category:
        cat_desc = CATEGORY_DESCRIPTORS.get(category.lower(), "")
        if cat_desc:
            parts.append(cat_desc)
        else:
            parts.append(category)

    # 4. Subcategory
    if subcategory and subcategory.lower() != category.lower():
        parts.append(subcategory)

    # 5. Library
    if library:
        parts.append(library)

    # 6. Tags
    if tags:
        parts.extend(tags[:5])

    # 7. Name-based keywords
    name_keywords = _extract_name_keywords(name)
    if name_keywords:
        parts.append(name_keywords)

    # 8. Genre hints from category + plugin
    genre_hints = _get_genre_hints(category, plugin)
    if genre_hints:
        parts.append(genre_hints)

    return ", ".join(parts)


def generate_description_from_record(record: object) -> str:
    """Generate description from a PresetRecord.

    Args:
        record: PresetRecord-like object with name, plugin, category, etc.

    Returns:
        Rich text description.
    """
    return generate_description(
        name=getattr(record, "name", ""),
        plugin=getattr(record, "plugin", ""),
        category=getattr(record, "category", ""),
        subcategory=getattr(record, "subcategory", ""),
        tags=getattr(record, "tags", None),
        library=getattr(record, "library", ""),
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _get_plugin_hint(plugin: str) -> str:
    """Get character hint for a plugin."""
    key = plugin.lower().strip()
    if key in PLUGIN_HINTS:
        return PLUGIN_HINTS[key]
    # Partial match
    for pattern, hint in PLUGIN_HINTS.items():
        if pattern in key or key in pattern:
            return hint
    return ""


def _extract_name_keywords(name: str) -> str:
    """Extract sound character keywords from preset name."""
    lower = name.lower()
    found: list[str] = []
    for pattern, keywords in NAME_HINTS.items():
        if re.search(pattern, lower):
            found.append(keywords)
    return ", ".join(found) if found else ""


def _get_genre_hints(category: str, plugin: str) -> str:
    """Get genre hints based on category and plugin."""
    hints: set[str] = set()

    if category:
        cat_genres = CATEGORY_GENRE_HINTS.get(category.lower(), "")
        if cat_genres:
            hints.update(cat_genres.split())

    if plugin:
        plugin_genres = PLUGIN_GENRE_HINTS.get(plugin.lower().strip(), "")
        if plugin_genres:
            hints.update(plugin_genres.split())
        # Partial match
        if not plugin_genres:
            for key, val in PLUGIN_GENRE_HINTS.items():
                if key in plugin.lower() or plugin.lower() in key:
                    hints.update(val.split())
                    break

    return " ".join(sorted(hints)) if hints else ""
