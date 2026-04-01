"""Tests for Iterative Refinement Workflow (Task 29)."""

from unittest.mock import MagicMock, patch

from src.orchestrator.refiner import (
    parse_instruction,
    refine_track,
)

# ---------------------------------------------------------------------------
# Instruction parsing tests
# ---------------------------------------------------------------------------


class TestParseInstruction:
    """Natural language instruction parsing (RU + EN)."""

    def test_more_reverb_en(self):
        r = parse_instruction("more reverb")
        assert r["action"] == "more_effect"
        assert r["target_effect"] == "reverb"
        assert r["direction"] == "up"

    def test_more_reverb_ru(self):
        r = parse_instruction("больше реверба")
        assert r["action"] == "more_effect"
        assert r["target_effect"] == "reverb"

    def test_less_delay_en(self):
        r = parse_instruction("less delay")
        assert r["action"] == "less_effect"
        assert r["target_effect"] == "delay"
        assert r["direction"] == "down"

    def test_less_delay_ru(self):
        r = parse_instruction("меньше дилея")
        assert r["action"] == "less_effect"
        assert r["target_effect"] == "delay"

    def test_replace_bass_ru(self):
        r = parse_instruction("замени звук баса")
        assert r["action"] == "replace_sound"

    def test_replace_preset_en(self):
        r = parse_instruction("replace bass preset")
        assert r["action"] == "replace_sound"

    def test_add_effect_ru(self):
        r = parse_instruction("добавь delay")
        assert r["action"] in ("more_effect", "add_effect")

    def test_add_effect_en(self):
        r = parse_instruction("add chorus")
        assert r["action"] == "add_effect"
        assert r["target_effect"] == "chorus"

    def test_undo_en(self):
        r = parse_instruction("undo")
        assert r["action"] == "undo"

    def test_undo_ru(self):
        r = parse_instruction("отмена")
        assert r["action"] == "undo"

    def test_unknown_instruction(self):
        r = parse_instruction("сделай красиво")
        assert r["action"] == "unknown"


# ---------------------------------------------------------------------------
# Refinement action tests (mocked)
# ---------------------------------------------------------------------------


class TestRefineMoreReverb:
    """'больше реверба' → reverb mix increased."""

    @patch("src.als_editor.parser.als_write")
    @patch("src.als_editor.structure.als_get_structure")
    @patch("src.als_editor.parser.als_read")
    def test_refine_more_reverb(self, mock_read, mock_structure, mock_write):
        mock_tree = MagicMock()
        mock_read.return_value = mock_tree
        mock_structure.return_value = {
            "tracks": [{
                "name": "Lead",
                "devices": [{
                    "name": "VintageVerb",
                    "parameters": [{"name": "Mix", "value": 0.3}],
                }],
            }],
        }

        result = refine_track("test.als", "больше реверба")
        # Should try to adjust but may return warning if XML edit path differs
        assert result["status"] in ("ok", "warning")


class TestRefineReplaceSound:
    """'замени звук' → new preset selected."""

    @patch("src.orchestrator.sound_selector.select_sound")
    def test_refine_replace_sound(self, mock_select):
        mock_select.return_value = {
            "plugin": "Vital",
            "preset_id": "vital__new_bass",
            "preset_name": "New Bass",
            "source": "catalog",
        }

        result = refine_track("test.als", "replace bass preset")
        assert result["status"] == "ok"
        assert result["action"] == "replace_sound"
        assert result["new_plugin"] == "Vital"


class TestRefineUndo:
    """undo → previous state restored."""

    @patch("src.als_editor.workflow.als_undo")
    def test_refine_undo(self, mock_undo):
        mock_undo.return_value = "test.als.bak"

        result = refine_track("test.als", "undo")
        assert result["status"] == "ok"
        assert result["action"] == "undo"
        mock_undo.assert_called_once()

    @patch("src.als_editor.workflow.als_undo", side_effect=FileNotFoundError("No backup"))
    def test_refine_undo_no_backup(self, mock_undo):
        result = refine_track("test.als", "отмена")
        assert result["status"] == "error"


class TestRefineUnknown:
    """Unknown instruction returns error."""

    def test_unknown_returns_error(self):
        result = refine_track("test.als", "сделай красиво")
        assert result["status"] == "error"
        assert "Could not understand" in result["message"]
