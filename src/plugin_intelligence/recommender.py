"""Effect chain recommender based on task description and available plugins.

Analyzes natural-language task descriptions (e.g. "warm up vocals",
"add punch to drums") and recommends ordered plugin chains with settings.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from src.shared.logger import get_logger

if TYPE_CHECKING:
    from src.plugin_intelligence.kb_reader import KnowledgeBaseReader

logger = get_logger(__name__)

# Task keyword → (track_type, roles to emphasize, extra notes)
TASK_PATTERNS: list[dict[str, Any]] = [
    # Vocal tasks
    {
        "keywords": ["vocal", "voice", "sing", "vox"],
        "track_type": "vocal",
        "roles": None,  # full chain
    },
    {
        "keywords": ["de-ess", "sibilance", "harsh vocal", "ssss"],
        "track_type": "vocal",
        "roles": ["de-esser", "dynamic_eq"],
    },
    {
        "keywords": ["pitch correction", "autotune", "auto-tune", "tune vocal"],
        "track_type": "vocal",
        "roles": ["pitch_correction"],
    },
    {
        "keywords": ["vocal reverb", "vocal space", "vocal depth"],
        "track_type": "vocal",
        "roles": ["reverb", "delay"],
    },
    {
        "keywords": ["vocal warmth", "warm vocal", "warm up vocal"],
        "track_type": "vocal",
        "roles": ["saturation", "compression", "additive_eq"],
    },
    # Drum tasks
    {
        "keywords": ["drum", "drums", "beat", "kick", "snare", "hat"],
        "track_type": "drums",
        "roles": None,
    },
    {
        "keywords": ["punchy", "punch", "drum punch", "transient"],
        "track_type": "drums",
        "roles": ["compression", "transient_shaping", "saturation"],
    },
    # Bass tasks
    {
        "keywords": ["bass", "808", "sub", "low end"],
        "track_type": "bass",
        "roles": None,
    },
    {
        "keywords": ["muddy bass", "clean bass", "bass clarity"],
        "track_type": "bass",
        "roles": ["eq", "compression"],
    },
    # Guitar tasks
    {
        "keywords": ["guitar", "acoustic", "electric guitar"],
        "track_type": "guitar",
        "roles": None,
    },
    # Synth tasks
    {
        "keywords": ["synth", "pad", "lead", "keys", "keyboard", "piano"],
        "track_type": "synth",
        "roles": None,
    },
    {
        "keywords": ["wide", "stereo", "widen", "spread"],
        "track_type": "synth",
        "roles": ["stereo_width"],
    },
    # Mix/general tasks
    {
        "keywords": ["muddy", "mud", "boxy", "boomy"],
        "track_type": None,
        "roles": ["eq"],
        "extra_settings": {"action": "cut 200-400Hz"},
    },
    {
        "keywords": ["harsh", "bright", "piercing", "sharp"],
        "track_type": None,
        "roles": ["eq", "dynamic_eq"],
        "extra_settings": {"action": "cut 2-5kHz or use dynamic EQ"},
    },
    {
        "keywords": ["thin", "empty", "no body"],
        "track_type": None,
        "roles": ["eq", "saturation"],
        "extra_settings": {"action": "boost 100-300Hz, add saturation for harmonics"},
    },
    {
        "keywords": ["compress", "dynamic", "even out", "level"],
        "track_type": None,
        "roles": ["compression"],
    },
    {
        "keywords": ["distort", "grit", "aggressive", "dirty"],
        "track_type": None,
        "roles": ["saturation"],
    },
    {
        "keywords": ["reverb", "space", "room", "ambience", "atmosphere"],
        "track_type": None,
        "roles": ["reverb"],
    },
    {
        "keywords": ["delay", "echo", "repeat"],
        "track_type": None,
        "roles": ["delay"],
    },
    {
        "keywords": ["lofi", "lo-fi", "vintage", "retro", "tape", "vinyl"],
        "track_type": None,
        "roles": ["saturation"],
        "extra_plugins": [
            {"name": "RC-20 Retro Color", "vendor": "XLN Audio", "role": "lofi",
             "settings": {"noise": "vinyl", "wobble": "tape", "mix": "60-80%"}},
        ],
    },
    # Mastering tasks
    {
        "keywords": ["master", "mastering", "final mix", "loudness", "lufs"],
        "track_type": "master",
        "roles": None,
    },
    {
        "keywords": ["limit", "ceiling", "loudness war"],
        "track_type": "master",
        "roles": ["limiter"],
    },
    # Sidechain
    {
        "keywords": ["sidechain", "pump", "ducking"],
        "track_type": None,
        "roles": ["compression"],
        "extra_plugins": [
            {"name": "Cableguys VolumeShaper", "vendor": "Cableguys", "role": "sidechain",
             "settings": {"mode": "volume shaping", "trigger": "kick pattern", "amount": "50-80%"}},
            {"name": "FabFilter Pro-C 2", "vendor": "FabFilter", "role": "sidechain_compressor",
             "settings": {"sidechain": "external", "ratio": "4:1", "attack": "fast", "release": "150ms"}},
        ],
    },
    # 808 processing
    {
        "keywords": ["808", "808 bass", "sub bass", "808 processing"],
        "track_type": "bass",
        "roles": ["eq", "saturation", "compression"],
        "extra_plugins": [
            {"name": "Serum", "vendor": "Xfer Records", "role": "808_synth",
             "settings": {"carrier": "40-60Hz sine", "fm_mod": "300-800Hz", "fm_depth": "10-15%",
                          "pitch_drop": "24 semitones over 40-60ms via ENV2"}},
            {"name": "FabFilter Saturn 2", "vendor": "FabFilter", "role": "808_saturation",
             "settings": {"band": "above 200Hz", "drive": "medium", "mix": "40%",
                          "note": "Generate upper harmonics for small speakers"}},
            {"name": "soothe2", "vendor": "oeksound", "role": "808_resonance",
             "settings": {"bands": "300-500Hz and 3-5kHz", "depth": "moderate"}},
        ],
    },
    # Parallel compression
    {
        "keywords": ["parallel compression", "parallel", "new york compression", "ny comp"],
        "track_type": None,
        "roles": ["compression"],
        "extra_plugins": [
            {"name": "Softube FET Comp", "vendor": "Softube", "role": "parallel_drums",
             "settings": {"ratio": "10:1", "attack": "1-5ms", "release": "50-80ms",
                          "gain_reduction": "10-15dB", "mix_blend": "-15dB"}},
            {"name": "Softube TLA-100A", "vendor": "Softube", "role": "parallel_vocal",
             "settings": {"gain_reduction": "3-6dB", "mix_blend": "-12dB",
                          "note": "Opto compression for vocals"}},
            {"name": "FabFilter Pro-C 2", "vendor": "FabFilter", "role": "parallel_bass",
             "settings": {"frequency": "below 150Hz only", "ratio": "3:1",
                          "attack": "60ms", "note": "Low-end parallel only"}},
        ],
    },
    # Streaming mastering
    {
        "keywords": ["streaming", "spotify", "apple music", "youtube", "streaming master"],
        "track_type": "master",
        "roles": ["eq", "compression", "limiter"],
        "extra_plugins": [
            {"name": "FabFilter Pro-L 2", "vendor": "FabFilter", "role": "streaming_limiter",
             "settings": {"target_lufs": -14.0, "ceiling": "-1.0dB",
                          "true_peak_ceiling": "-2.0dBTP for loud tracks",
                          "note": "Spotify normalizes to -14 LUFS, recommend -2 dBTP for Ogg/AAC encoding"}},
        ],
    },
    # Sidechain vocal clarity
    {
        "keywords": ["vocal clarity", "vocal sits", "vocal space", "clear vocal", "vocal sidechain"],
        "track_type": "vocal",
        "roles": ["dynamic_eq", "compression"],
        "extra_plugins": [
            {"name": "FabFilter Pro-C 2", "vendor": "FabFilter", "role": "sidechain_reverb_vocal",
             "settings": {"sidechain_from": "dry vocal", "band": "2-5kHz",
                          "attack": "20-30ms", "release": "150-250ms", "ratio": "3:1",
                          "note": "Sidechain reverb bus from dry vocal for clarity"}},
            {"name": "FabFilter Pro-Q 3", "vendor": "FabFilter", "role": "sidechain_synth_vocal",
             "settings": {"sidechain_from": "vocal", "band": "1-3kHz dynamic",
                          "attack": "10-20ms", "release": "100ms",
                          "note": "Duck synths in vocal frequency range"}},
        ],
    },
    # De-essing advanced
    {
        "keywords": ["advanced de-ess", "sibilance control", "multi de-ess"],
        "track_type": "vocal",
        "roles": ["de-esser"],
        "extra_plugins": [
            {"name": "FabFilter Pro-DS", "vendor": "FabFilter", "role": "primary_deesser",
             "settings": {"frequency": "6-8kHz", "threshold": "-20dB", "range": "6dB"}},
            {"name": "Antares Vocal De-Esser", "vendor": "Antares", "role": "ai_deesser",
             "settings": {"soft_consonants": "S,Sh,Z", "hard_consonants": "T,Ch,K",
                          "note": "AI-based, separate soft/hard consonant control"}},
            {"name": "Techivation T-De-Esser 2", "vendor": "Techivation", "role": "backup_deesser",
             "settings": {"band": "3-9kHz", "ratio": "3:1", "mode": "dual-band"}},
        ],
    },
    # Transient processing
    {
        "keywords": ["transient", "attack", "snap", "punch drums", "drum transient"],
        "track_type": "drums",
        "roles": ["transient_shaping"],
        "extra_plugins": [
            {"name": "Oeksound Spiff", "vendor": "oeksound", "role": "adaptive_transient",
             "settings": {"mode": "cut or boost", "delta_listen": True,
                          "note": "Adaptive transient processor, $159, use Delta to audition"}},
            {"name": "Boz Digital Transgressor 3", "vendor": "Boz Digital", "role": "split_transient",
             "settings": {"attack_eq": "boost 3-5kHz", "sustain_eq": "cut 200-500Hz",
                          "note": "Separate EQ for attack and sustain portions"}},
            {"name": "iZotope Neutron 5", "vendor": "iZotope", "role": "unmask_transient",
             "settings": {"unmask": "enabled", "clipper": "soft, threshold -3dB",
                          "note": "Unmask module resolves frequency conflicts"}},
        ],
    },
]

# Fallback plugins for common roles when no specific track type is matched
GENERIC_ROLE_PLUGINS: dict[str, list[dict[str, Any]]] = {
    "eq": [
        {"name": "FabFilter Pro-Q 3", "vendor": "FabFilter",
         "settings": {"mode": "surgical or broad", "note": "Use dynamic bands where possible"}},
    ],
    "dynamic_eq": [
        {"name": "soothe2", "vendor": "oeksound",
         "settings": {"target": "resonances", "depth": "moderate"}},
        {"name": "FabFilter Pro-Q 3", "vendor": "FabFilter",
         "settings": {"mode": "dynamic", "note": "Enable dynamic on relevant bands"}},
    ],
    "compression": [
        {"name": "FabFilter Pro-C 2", "vendor": "FabFilter",
         "settings": {"ratio": "3:1", "attack": "10-30ms", "release": "auto"}},
    ],
    "saturation": [
        {"name": "Soundtoys Decapitator", "vendor": "Soundtoys",
         "settings": {"drive": "low-medium", "style": "tape or tube", "mix": "20-50%"}},
        {"name": "FabFilter Saturn 2", "vendor": "FabFilter",
         "settings": {"drive": "low-medium", "bands": "multiband", "mix": "30-60%"}},
    ],
    "reverb": [
        {"name": "Valhalla VintageVerb", "vendor": "Valhalla DSP",
         "settings": {"type": "plate or hall", "decay": "1.5-3s", "mix": "15-30%"}},
        {"name": "FabFilter Pro-R", "vendor": "FabFilter",
         "settings": {"decay": "adaptive", "mix": "15-25%"}},
    ],
    "delay": [
        {"name": "Valhalla Delay", "vendor": "Valhalla DSP",
         "settings": {"time": "1/4 or 1/8 dotted", "feedback": "20-30%", "mix": "10-20%"}},
        {"name": "Soundtoys EchoBoy", "vendor": "Soundtoys",
         "settings": {"style": "tape or analog", "time": "sync to tempo", "mix": "10-20%"}},
    ],
    "limiter": [
        {"name": "FabFilter Pro-L 2", "vendor": "FabFilter",
         "settings": {"ceiling": "-1.0dB", "style": "modern", "target": "-14 LUFS"}},
    ],
    "stereo_width": [
        {"name": "iZotope Ozone Imager", "vendor": "iZotope",
         "settings": {"width": "+15%", "mono_below": "200Hz"}},
    ],
    "de-esser": [
        {"name": "FabFilter Pro-DS", "vendor": "FabFilter",
         "settings": {"frequency": "6-8kHz", "threshold": "-20dB", "range": "6dB"}},
    ],
    "pitch_correction": [
        {"name": "Antares Auto-Tune Pro", "vendor": "Antares",
         "settings": {"retune_speed": "depends on style", "humanize": "40-60%"}},
    ],
    "transient_shaping": [
        {"name": "iZotope Neutron Transient Shaper", "vendor": "iZotope",
         "settings": {"attack": "+10-20%", "sustain": "-5 to +5%"}},
    ],
}


class PluginRecommender:
    """Recommends plugin chains based on natural-language task descriptions.

    Analyzes the task description, matches against known patterns,
    and returns an ordered list of plugin recommendations with settings.
    Optionally enriches chains with genre-specific KB data.
    """

    def __init__(self, kb: KnowledgeBaseReader | None = None) -> None:
        self._kb = kb

    @property
    def kb(self) -> KnowledgeBaseReader:
        """Lazy-init KB reader."""
        if self._kb is None:
            from src.plugin_intelligence.kb_reader import KnowledgeBaseReader
            self._kb = KnowledgeBaseReader()
        return self._kb

    def suggest_chain(
        self,
        task: str,
        available_plugins: list[str] | None = None,
        genre: str | None = None,
    ) -> list[dict[str, Any]]:
        """Suggest an effect chain for a described task.

        Args:
            task: Natural-language description (e.g. "warm up vocals",
                  "add punch to drums", "clean up muddy mix").
            available_plugins: If provided, prioritizes these plugins.
            genre: If provided, enriches chain with genre-specific KB settings.

        Returns:
            Ordered list of plugin recommendations:
            [{name, vendor, role, settings, step, available}, ...]
        """
        task_lower = task.lower()
        matches = self._match_patterns(task_lower)

        if not matches:
            logger.info("No pattern match for task: '%s', returning generic suggestion", task)
            chain = self._generic_suggestion(task_lower, available_plugins)
        else:
            chain = self._build_chain(matches, available_plugins)

        if genre:
            chain = self._enrich_with_kb(chain, genre)

        logger.info("Suggested %d-step chain for task: '%s'", len(chain), task)
        return chain

    def suggest_chain_for_genre(
        self,
        task: str,
        genre: str,
        available_plugins: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        """Suggest a chain with genre-specific KB enrichment.

        Convenience wrapper around suggest_chain with genre parameter.
        """
        return self.suggest_chain(task, available_plugins, genre=genre)

    def _enrich_with_kb(self, chain: list[dict[str, Any]], genre: str) -> list[dict[str, Any]]:
        """Enrich chain steps with genre-specific settings from KB."""
        for step in chain:
            plugin_name = step.get("name", "")
            kb_settings = self.kb.get_genre_settings(plugin_name, genre)
            if kb_settings:
                step["settings"] = {**step["settings"], "kb_genre_tip": kb_settings.get("tip", "")}
                step["kb_source"] = True
        return chain

    def suggest_for_problem(
        self,
        problem: str,
        track_type: str = "",
        available_plugins: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        """Suggest fixes for a specific mixing problem.

        Args:
            problem: Description of the problem (e.g. "too muddy", "harsh highs").
            track_type: Optional track type for context.
            available_plugins: Filter by available plugins.

        Returns:
            Ordered list of fix recommendations.
        """
        combined = f"{problem} {track_type}".strip()
        return self.suggest_chain(combined, available_plugins)

    def suggest_sidechain(
        self,
        available_plugins: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        """Suggest sidechain compression setup.

        Returns:
            Sidechain chain recommendations.
        """
        return self.suggest_chain("sidechain pump", available_plugins)

    def _match_patterns(self, task_lower: str) -> list[dict[str, Any]]:
        """Find all matching task patterns."""
        matches = []
        for pattern in TASK_PATTERNS:
            if any(kw in task_lower for kw in pattern["keywords"]):
                matches.append(pattern)
        return matches

    def _build_chain(
        self,
        matches: list[dict[str, Any]],
        available_plugins: list[str] | None,
    ) -> list[dict[str, Any]]:
        """Build an ordered chain from matched patterns."""
        seen_roles: set[str] = set()
        chain: list[dict[str, Any]] = []
        step = 1

        # Collect target roles from all matches
        target_roles: list[str] = []
        extra_plugins: list[dict[str, Any]] = []

        for match in matches:
            roles = match.get("roles")
            if roles is None:
                # Full chain — get all roles for the track type
                track_type = match.get("track_type", "")
                if track_type:
                    target_roles.extend(GENERIC_ROLE_PLUGINS.keys())
                else:
                    target_roles.extend(["eq", "compression", "saturation", "reverb"])
            else:
                target_roles.extend(roles)

            if "extra_plugins" in match:
                extra_plugins.extend(match["extra_plugins"])

        # Build chain from roles
        for role in target_roles:
            if role in seen_roles:
                continue
            seen_roles.add(role)

            plugins_for_role = GENERIC_ROLE_PLUGINS.get(role, [])
            for plugin_info in plugins_for_role:
                entry = {
                    "step": step,
                    "name": plugin_info["name"],
                    "vendor": plugin_info.get("vendor", ""),
                    "role": role,
                    "settings": plugin_info.get("settings", {}),
                    "available": _is_available(plugin_info["name"], available_plugins),
                }
                chain.append(entry)
                step += 1

        # Add extra plugins
        for ep in extra_plugins:
            entry = {
                "step": step,
                "name": ep["name"],
                "vendor": ep.get("vendor", ""),
                "role": ep.get("role", "extra"),
                "settings": ep.get("settings", {}),
                "available": _is_available(ep["name"], available_plugins),
            }
            chain.append(entry)
            step += 1

        # Merge extra settings from matches
        for match in matches:
            if "extra_settings" in match:
                for entry in chain:
                    if entry["role"] in (match.get("roles") or []):
                        entry["settings"] = {**entry["settings"], **match["extra_settings"]}

        return chain

    def _generic_suggestion(
        self,
        task_lower: str,
        available_plugins: list[str] | None,
    ) -> list[dict[str, Any]]:
        """Fallback: suggest a basic chain when no patterns match."""
        chain = []
        step = 1
        for role in ["eq", "compression", "reverb"]:
            for plugin_info in GENERIC_ROLE_PLUGINS.get(role, []):
                chain.append({
                    "step": step,
                    "name": plugin_info["name"],
                    "vendor": plugin_info.get("vendor", ""),
                    "role": role,
                    "settings": plugin_info.get("settings", {}),
                    "available": _is_available(plugin_info["name"], available_plugins),
                })
                step += 1
        return chain


# --- Helpers ---


def _is_available(plugin_name: str, available_plugins: list[str] | None) -> bool:
    """Check if a plugin is in the available list."""
    if available_plugins is None:
        return True
    name_lower = plugin_name.lower()
    return any(
        avail.lower() in name_lower or name_lower in avail.lower()
        for avail in available_plugins
    )
