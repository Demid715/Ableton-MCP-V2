"""Iterative Refinement Workflow — modify existing tracks based on instructions.

Supports natural language refinement:
- "больше реверба" → increase reverb mix
- "замени звук баса" → swap bass preset
- "добавь delay на лид" → add delay effect
- undo → revert to previous state
"""

from __future__ import annotations

import re
from typing import Any

from src.shared.logger import get_logger

logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# Refinement instruction parser
# ---------------------------------------------------------------------------

# Patterns for recognizing refinement instructions (RU + EN)
REFINEMENT_PATTERNS: dict[str, list[str]] = {
    "more_effect": [
        r"больше\s+(reverb|delay|реверб[аоу]?|дилей?[аяу]?|хорус[аоу]?|chorus)",
        r"more\s+(reverb|delay|chorus|saturation|compression|distortion)",
        r"добавь\s+(reverb|delay|реверб[аоу]?|дилей?[аяу]?|хорус[аоу]?|chorus)",
        r"усиль\s+(reverb|delay|реверб[аоу]?|дилей?[аяу]?)",
        r"increase\s+(reverb|delay|chorus|saturation|compression)",
    ],
    "less_effect": [
        r"меньше\s+(reverb|delay|реверб[аоу]?|дилей?[аяу]?|хорус[аоу]?|chorus)",
        r"less\s+(reverb|delay|chorus|saturation|compression|distortion)",
        r"убери\s+(reverb|delay|реверб[аоу]?|дилей?[аяу]?)",
        r"убав[ьи]\s+(reverb|delay|реверб[аоу]?|дилей?[аяу]?)",
        r"decrease\s+(reverb|delay|chorus|saturation|compression)",
    ],
    "replace_sound": [
        r"замени\s+(звук|пресет|инструмент|бас|лид|пэд|pad|bass|lead|synth)",
        r"replace\s+(sound|preset|instrument|bass|lead|pad|synth)",
        r"поменяй\s+(звук|пресет|инструмент)",
        r"swap\s+(sound|preset|instrument)",
    ],
    "add_effect": [
        r"добавь\s+(эффект|effect|delay|reverb|chorus|distortion|eq|compression)",
        r"add\s+(effect|delay|reverb|chorus|distortion|eq|compression)",
        r"поставь\s+(эффект|delay|reverb|chorus|distortion)",
    ],
    "change_volume": [
        r"(громче|louder|погромче)\s*(бас|bass|drums|ударные|lead|лид|pad|пэд)?",
        r"(тише|quieter|потише)\s*(бас|bass|drums|ударные|lead|лид|pad|пэд)?",
    ],
    "undo": [
        r"^undo$",
        r"^отмен[аиу]$",
        r"^верни$",
        r"^откати$",
    ],
}

# Effect name normalization
EFFECT_ALIASES: dict[str, str] = {
    "реверб": "reverb", "реверба": "reverb", "ревербу": "reverb",
    "дилей": "delay", "дилея": "delay",
    "хорус": "chorus",
    "сатурация": "saturation",
    "компрессия": "compression",
    "дисторшн": "distortion",
}

# Track type aliases
TRACK_ALIASES: dict[str, str] = {
    "бас": "bass", "баса": "bass", "басу": "bass",
    "лид": "lead", "лида": "lead",
    "пэд": "pad", "пэда": "pad",
    "ударные": "drums", "ударных": "drums",
    "синт": "synth", "синта": "synth",
    "клавиши": "keys",
}


def parse_instruction(instruction: str) -> dict[str, Any]:
    """Parse a natural language refinement instruction.

    Args:
        instruction: Free-form text (RU or EN).

    Returns:
        Dict with: action, target_effect, target_track, direction, raw_instruction.
    """
    text = instruction.strip().lower()

    result: dict[str, Any] = {
        "action": "unknown",
        "target_effect": "",
        "target_track": "",
        "direction": "",
        "raw_instruction": instruction,
    }

    for action, patterns in REFINEMENT_PATTERNS.items():
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                result["action"] = action
                if match.groups():
                    captured = match.group(1)
                    # Normalize captured value
                    normalized = EFFECT_ALIASES.get(captured, captured)
                    track_norm = TRACK_ALIASES.get(captured, "")

                    if action in ("more_effect", "less_effect", "add_effect"):
                        result["target_effect"] = normalized
                        result["direction"] = "up" if action in ("more_effect", "add_effect") else "down"
                    elif action == "replace_sound":
                        result["target_track"] = track_norm or captured
                    elif action == "change_volume":
                        result["direction"] = "up" if captured in ("громче", "louder", "погромче") else "down"
                        if len(match.groups()) > 1 and match.group(2):
                            result["target_track"] = TRACK_ALIASES.get(match.group(2), match.group(2))
                return result

    return result


def refine_track(
    als_path: str,
    instruction: str,
) -> dict[str, Any]:
    """Apply a refinement instruction to an existing .als project.

    Args:
        als_path: Path to .als file.
        instruction: Natural language instruction.

    Returns:
        Dict with status, action taken, details.
    """
    parsed = parse_instruction(instruction)
    action = parsed["action"]

    if action == "undo":
        return _do_undo(als_path)

    if action == "more_effect":
        return _adjust_effect(als_path, parsed["target_effect"], direction="up")

    if action == "less_effect":
        return _adjust_effect(als_path, parsed["target_effect"], direction="down")

    if action == "replace_sound":
        return _replace_sound(als_path, parsed["target_track"])

    if action == "add_effect":
        return _add_effect(als_path, parsed["target_effect"])

    if action == "change_volume":
        return _change_volume(als_path, parsed["target_track"], parsed["direction"])

    return {
        "status": "error",
        "message": f"Could not understand instruction: {instruction}",
        "parsed": parsed,
    }


# ---------------------------------------------------------------------------
# Refinement actions
# ---------------------------------------------------------------------------


def _do_undo(als_path: str) -> dict[str, Any]:
    """Undo last change using als_undo."""
    try:
        from pathlib import Path

        from src.als_editor.workflow import als_undo

        result_path = als_undo(Path(als_path))
        return {
            "status": "ok",
            "action": "undo",
            "message": f"Reverted to previous state: {result_path}",
        }
    except Exception as e:
        return {"status": "error", "action": "undo", "message": str(e)}


def _adjust_effect(
    als_path: str,
    effect_name: str,
    direction: str,
) -> dict[str, Any]:
    """Adjust an effect parameter (increase/decrease mix/amount)."""
    try:
        from src.als_editor.parser import als_read, als_write
        from src.als_editor.structure import als_get_structure

        tree = als_read(als_path)
        structure = als_get_structure(tree)

        adjusted = 0
        for track in structure.get("tracks", []):
            for device in track.get("devices", []):
                dev_name = device.get("name", "").lower()
                if effect_name.lower() in dev_name:
                    # Find Mix/DryWet parameter and adjust
                    for param in device.get("parameters", []):
                        p_name = param.get("name", "").lower()
                        if any(k in p_name for k in ["mix", "dry/wet", "drywet", "amount"]):
                            current = param.get("value", 0.5)
                            delta = 0.15 if direction == "up" else -0.15
                            new_val = max(0.0, min(1.0, current + delta))
                            param["value"] = new_val
                            adjusted += 1

        if adjusted > 0:
            als_write(tree, als_path)
            return {
                "status": "ok",
                "action": f"{'increase' if direction == 'up' else 'decrease'}_{effect_name}",
                "adjusted_count": adjusted,
                "direction": direction,
            }

        return {
            "status": "warning",
            "action": f"adjust_{effect_name}",
            "message": f"No {effect_name} found on any track",
        }
    except Exception as e:
        return {"status": "error", "action": f"adjust_{effect_name}", "message": str(e)}


def _replace_sound(
    als_path: str,
    target_track: str,
) -> dict[str, Any]:
    """Replace a sound/preset on a track."""
    try:
        from src.orchestrator.sound_selector import select_sound

        # Search for a new preset
        selection = select_sound(
            track_type=target_track or "synth",
            n_candidates=10,
        )

        return {
            "status": "ok",
            "action": "replace_sound",
            "target_track": target_track,
            "new_plugin": selection.get("plugin", ""),
            "new_preset": selection.get("preset_name", ""),
            "source": selection.get("source", ""),
            "note": "Preset selected. Load via Browser API or ADG template.",
        }
    except Exception as e:
        return {"status": "error", "action": "replace_sound", "message": str(e)}


def _add_effect(
    als_path: str,
    effect_name: str,
) -> dict[str, Any]:
    """Suggest and add an effect to a track."""
    try:
        from src.plugin_intelligence.recommender import PluginRecommender

        rec = PluginRecommender()
        suggestions = rec.suggest_chain(task=f"add {effect_name}")

        if suggestions:
            return {
                "status": "ok",
                "action": "add_effect",
                "effect": effect_name,
                "suggestion": suggestions[0] if suggestions else {},
                "note": "Load via Browser API or ADG template.",
            }

        return {
            "status": "warning",
            "action": "add_effect",
            "message": f"No plugin suggestion for {effect_name}",
        }
    except Exception as e:
        return {"status": "error", "action": "add_effect", "message": str(e)}


def _change_volume(
    als_path: str,
    target_track: str,
    direction: str,
) -> dict[str, Any]:
    """Change volume of a specific track or master."""
    try:
        from src.als_editor.parser import als_read, als_write
        from src.als_editor.structure import als_get_structure

        tree = als_read(als_path)
        structure = als_get_structure(tree)

        adjusted = False
        for track in structure.get("tracks", []):
            track_name = track.get("name", "").lower()
            track_type = track.get("type", "").lower()
            if target_track and target_track.lower() not in (track_name, track_type):
                continue

            # Adjust track volume
            current_vol = track.get("volume", 0.85)
            delta = 0.08 if direction == "up" else -0.08
            new_vol = max(0.0, min(1.0, current_vol + delta))
            track["volume"] = new_vol
            adjusted = True
            if target_track:
                break

        if adjusted:
            als_write(tree, als_path)
            return {
                "status": "ok",
                "action": "change_volume",
                "target": target_track or "all",
                "direction": direction,
            }

        return {
            "status": "warning",
            "action": "change_volume",
            "message": f"Track '{target_track}' not found",
        }
    except Exception as e:
        return {"status": "error", "action": "change_volume", "message": str(e)}
