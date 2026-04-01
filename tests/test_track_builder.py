"""Tests for AI Producer — Track Builder (Task 26)."""

from unittest.mock import MagicMock, patch

from src.orchestrator.track_builder import (
    ArrangementPlan,
    TrackPlan,
    _generate_midi_for_section,
    _get_midi_style,
    _is_track_active,
    _plan_automation,
    _plan_track_sections,
    _sections_to_markers,
    _set_tempo_xml,
    build_track,
    create_full_track,
    create_track_plan,
)

# ---------------------------------------------------------------------------
# Planning phase tests
# ---------------------------------------------------------------------------


class TestCreateTrackPlan:
    """create_track_plan must produce valid ArrangementPlan."""

    def test_dark_rnb_creates_plan(self):
        plan = create_track_plan("dark_rnb", bpm=95, key="Cm")
        assert isinstance(plan, ArrangementPlan)
        assert plan.genre == "dark_rnb"
        assert plan.bpm == 95
        assert plan.key == "Cm"

    def test_plan_has_tracks(self):
        plan = create_track_plan("dark_rnb", bpm=95, key="Cm")
        # rnb_modern template (fallback for dark_rnb) has 8 tracks,
        # minus 2 vocal tracks = at least 5 instrument tracks
        assert len(plan.tracks) >= 5

    def test_trap_plan(self):
        plan = create_track_plan("trap", bpm=140, key="Cm")
        assert plan.genre == "trap"
        assert plan.bpm == 140
        assert len(plan.tracks) >= 4

    def test_plan_has_sections(self):
        plan = create_track_plan("dark_rnb", bpm=95, key="Cm")
        assert len(plan.sections) >= 4
        assert all("name" in s for s in plan.sections)
        assert all("bars" in s for s in plan.sections)

    def test_plan_has_markers(self):
        plan = create_track_plan("dark_rnb", bpm=95, key="Cm")
        assert len(plan.markers) >= 4
        assert all("name" in m for m in plan.markers)
        assert all("time" in m for m in plan.markers)

    def test_plan_total_bars(self):
        plan = create_track_plan("dark_rnb", bpm=95, key="Cm")
        expected = sum(s["bars"] for s in plan.sections)
        assert plan.total_bars == expected

    def test_plan_chord_progression(self):
        plan = create_track_plan("dark_rnb", bpm=95, key="Cm")
        assert isinstance(plan.chord_progression, list)
        assert len(plan.chord_progression) >= 1

    def test_custom_sections(self):
        custom = [
            {"name": "Intro", "bars": 4, "energy": 0.2},
            {"name": "Drop", "bars": 16, "energy": 1.0},
        ]
        plan = create_track_plan("trap", bpm=140, key="Cm", sections=custom)
        assert plan.total_bars == 20
        assert len(plan.sections) == 2

    def test_unknown_genre_fallback(self):
        """Unknown genre should fall back to rnb_modern, not crash."""
        plan = create_track_plan("unknown_genre_xyz", bpm=100, key="C")
        assert isinstance(plan, ArrangementPlan)
        assert len(plan.tracks) >= 1


# ---------------------------------------------------------------------------
# Track section planning
# ---------------------------------------------------------------------------


class TestTrackSectionPlanning:
    """Track section helpers."""

    def test_is_track_active_drums_chorus(self):
        assert _is_track_active("drums", "Chorus 1", 0.8) is True

    def test_is_track_active_drums_quiet_intro(self):
        assert _is_track_active("drums", "Intro", 0.2) is False

    def test_is_track_active_bass_low_energy(self):
        assert _is_track_active("bass", "Intro", 0.2) is False

    def test_is_track_active_bass_verse(self):
        assert _is_track_active("bass", "Verse 1", 0.5) is True

    def test_get_midi_style_drums_trap(self):
        assert _get_midi_style("drums", "trap") == "trap"

    def test_get_midi_style_drums_dark_rnb(self):
        assert _get_midi_style("drums", "dark_rnb") == "rnb"

    def test_plan_track_sections_returns_list(self):
        sections = [
            {"name": "Intro", "bars": 8, "energy": 0.3},
            {"name": "Verse", "bars": 16, "energy": 0.6},
        ]
        result = _plan_track_sections(
            "Bass", "bass", sections, "C", "minor", ["Cm"], "rnb", 95,
        )
        assert isinstance(result, list)
        # Bass not active at energy 0.3, active at 0.6
        assert len(result) == 1
        assert result[0]["name"] == "Bass - Verse"


# ---------------------------------------------------------------------------
# Automation & Markers
# ---------------------------------------------------------------------------


class TestAutomationAndMarkers:
    """Automation planning and marker generation."""

    def test_plan_automation_has_volume(self):
        sections = [
            {"name": "Intro", "bars": 8, "energy": 0.3},
            {"name": "Chorus", "bars": 8, "energy": 0.9},
        ]
        autos = _plan_automation("synth", sections)
        assert len(autos) >= 1
        assert autos[0]["param_name"] == "Volume"
        assert len(autos[0]["points"]) >= 2

    def test_sections_to_markers(self):
        sections = [
            {"name": "Intro", "bars": 8},
            {"name": "Verse", "bars": 16},
            {"name": "Chorus", "bars": 8},
        ]
        markers = _sections_to_markers(sections)
        assert len(markers) == 3
        assert markers[0] == {"name": "Intro", "time": 0.0}
        assert markers[1] == {"name": "Verse", "time": 32.0}  # 8*4
        assert markers[2] == {"name": "Chorus", "time": 96.0}  # (8+16)*4


# ---------------------------------------------------------------------------
# MIDI generation
# ---------------------------------------------------------------------------


class TestMidiGeneration:
    """_generate_midi_for_section with mocked generators."""

    def test_generate_drums(self):
        with patch.dict(
            "sys.modules",
            {"src.ableton_control.midi_generator": MagicMock(
                generate_drum_pattern=MagicMock(
                    return_value=[{"pitch": 36, "time": 0.0, "duration": 0.5, "velocity": 100}],
                ),
            )},
        ):
            # Force re-import by clearing any cached import
            section = {
                "track_type": "drums", "key": "C", "scale": "minor",
                "chords": [], "style": "trap", "bars": 4, "bpm": 140, "energy": 0.8,
            }
            notes = _generate_midi_for_section(section)
            assert len(notes) == 1

    def test_generate_bass(self):
        with patch.dict(
            "sys.modules",
            {"src.ableton_control.midi_generator": MagicMock(
                generate_bass_line=MagicMock(
                    return_value=[{"pitch": 36, "time": 0.0, "duration": 4.0, "velocity": 80}],
                ),
            )},
        ):
            section = {
                "track_type": "bass", "key": "C", "scale": "minor",
                "chords": ["Cm"], "style": "rnb", "bars": 4, "bpm": 95, "energy": 0.5,
            }
            notes = _generate_midi_for_section(section)
            assert len(notes) == 1

    def test_generate_unknown_type_returns_empty(self):
        section = {
            "track_type": "unknown", "key": "C", "scale": "minor",
            "chords": [], "style": "rnb", "bars": 4, "bpm": 95, "energy": 0.5,
        }
        notes = _generate_midi_for_section(section)
        assert notes == []


# ---------------------------------------------------------------------------
# Build phase tests (mocked ALS Editor)
# ---------------------------------------------------------------------------


class TestBuildTrack:
    """build_track must call ALS Editor functions correctly."""

    def _make_plan(self) -> ArrangementPlan:
        return ArrangementPlan(
            genre="dark_rnb",
            bpm=95,
            key="Cm",
            tracks=[
                TrackPlan(
                    name="Drums",
                    track_type="drums",
                    sections=[{
                        "name": "Drums - Verse",
                        "position": 0.0,
                        "length": 64.0,
                        "track_type": "drums",
                        "key": "C",
                        "scale": "minor",
                        "chords": [],
                        "style": "rnb",
                        "bars": 16,
                        "bpm": 95,
                        "energy": 0.5,
                    }],
                    automation=[{
                        "param_name": "Volume",
                        "points": [[0.0, 0.0], [32.0, 0.8]],
                    }],
                ),
                TrackPlan(
                    name="Bass",
                    track_type="bass",
                    sections=[{
                        "name": "Bass - Verse",
                        "position": 32.0,
                        "length": 64.0,
                        "track_type": "bass",
                        "key": "C",
                        "scale": "minor",
                        "chords": ["Cm"],
                        "style": "rnb",
                        "bars": 16,
                        "bpm": 95,
                        "energy": 0.6,
                    }],
                ),
            ],
            sections=[
                {"name": "Intro", "bars": 8, "energy": 0.3},
                {"name": "Verse", "bars": 16, "energy": 0.6},
            ],
            markers=[
                {"name": "Intro", "time": 0.0},
                {"name": "Verse", "time": 32.0},
            ],
            total_bars=24,
        )

    @patch("src.orchestrator.track_builder._generate_midi_for_section")
    @patch("src.als_editor.song_structure.als_set_markers")
    @patch("src.als_editor.automation.als_add_automation")
    @patch("src.als_editor.midi_clip.als_add_midi_clip")
    @patch("src.als_editor.parser.als_write")
    @patch("src.als_editor.parser.als_read")
    def test_build_track_calls_als_editor(
        self, mock_read, mock_write, mock_add_clip, mock_add_auto,
        mock_set_markers, mock_gen_midi,
    ):
        mock_tree = MagicMock()
        mock_read.return_value = mock_tree
        mock_gen_midi.return_value = [{"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 100}]
        mock_add_clip.return_value = mock_tree
        mock_add_auto.return_value = mock_tree
        mock_set_markers.return_value = mock_tree

        plan = self._make_plan()
        result = build_track(plan, "test.als")

        assert result["status"] == "ok"
        assert result["bpm"] == 95
        assert result["tracks"] == 2
        assert result["clips_added"] == 2
        assert result["automations_added"] == 1
        mock_read.assert_called_once_with("test.als")
        mock_write.assert_called_once()
        mock_set_markers.assert_called_once()

    @patch("src.orchestrator.track_builder._generate_midi_for_section")
    @patch("src.als_editor.song_structure.als_set_markers")
    @patch("src.als_editor.automation.als_add_automation")
    @patch("src.als_editor.midi_clip.als_add_midi_clip")
    @patch("src.als_editor.parser.als_write")
    @patch("src.als_editor.parser.als_read")
    def test_build_track_has_arrangement_clips(
        self, mock_read, mock_write, mock_add_clip, mock_add_auto,
        mock_set_markers, mock_gen_midi,
    ):
        mock_tree = MagicMock()
        mock_read.return_value = mock_tree
        mock_gen_midi.return_value = [{"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 100}]
        mock_add_clip.return_value = mock_tree
        mock_set_markers.return_value = mock_tree

        plan = self._make_plan()
        result = build_track(plan, "test.als")

        # als_add_midi_clip should be called for each section with notes
        assert mock_add_clip.call_count == 2
        assert result["clips_added"] == 2

    @patch("src.orchestrator.track_builder._generate_midi_for_section")
    @patch("src.als_editor.song_structure.als_set_markers")
    @patch("src.als_editor.automation.als_add_automation")
    @patch("src.als_editor.midi_clip.als_add_midi_clip")
    @patch("src.als_editor.parser.als_write")
    @patch("src.als_editor.parser.als_read")
    def test_build_track_has_automation(
        self, mock_read, mock_write, mock_add_clip, mock_add_auto,
        mock_set_markers, mock_gen_midi,
    ):
        mock_tree = MagicMock()
        mock_read.return_value = mock_tree
        mock_gen_midi.return_value = [{"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 100}]
        mock_add_clip.return_value = mock_tree
        mock_add_auto.return_value = mock_tree
        mock_set_markers.return_value = mock_tree

        plan = self._make_plan()
        result = build_track(plan, "test.als")

        assert mock_add_auto.call_count == 1
        assert result["automations_added"] == 1


# ---------------------------------------------------------------------------
# create_full_track (combined)
# ---------------------------------------------------------------------------


class TestCreateFullTrack:
    """create_full_track — plan + build combined."""

    def test_no_als_path_returns_error(self):
        result = create_full_track(genre="dark_rnb", als_path="")
        assert result == {"error": "als_path is required"}

    @patch("src.orchestrator.track_builder.build_track")
    @patch("src.orchestrator.track_builder.create_track_plan")
    def test_full_track_calls_plan_and_build(self, mock_plan, mock_build):
        mock_plan.return_value = ArrangementPlan(genre="dark_rnb", bpm=95, key="Cm")
        mock_build.return_value = {"status": "ok", "tracks": 5}

        result = create_full_track("dark_rnb", bpm=95, key="Cm", als_path="test.als")
        assert result["status"] == "ok"
        mock_plan.assert_called_once()
        mock_build.assert_called_once()


# ---------------------------------------------------------------------------
# set_tempo XML
# ---------------------------------------------------------------------------


class TestSetTempoXml:
    """_set_tempo_xml modifies XML correctly."""

    def test_set_tempo_mock(self):
        """set_tempo should set Value attribute on Tempo Manual element."""
        from lxml import etree

        xml = (
            '<Ableton><LiveSet>'
            '<MasterTrack><DeviceChain><Mixer>'
            '<Tempo><Manual Value="120.0"/></Tempo>'
            '</Mixer></DeviceChain></MasterTrack>'
            '</LiveSet></Ableton>'
        )
        tree = etree.ElementTree(etree.fromstring(xml))
        _set_tempo_xml(tree, 95)
        el = tree.find(".//LiveSet/MasterTrack/DeviceChain/Mixer/Tempo/Manual")
        assert el is not None
        assert el.get("Value") == "95.0"
