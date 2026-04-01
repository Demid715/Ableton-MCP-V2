"""End-to-end integration tests with mocks (no real Ableton/audio devices needed).

Verifies full pipelines:
1. Ableton: create track → add clip → add notes → verify structure
2. Audio: capture buffer → analyze spectrum → get LUFS
3. Plugins: scan → catalog → find effect → suggest chain
"""

import os
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock

import numpy as np
import pytest

from src.ableton_control.clip_manager import ClipManager
from src.ableton_control.midi_generator import generate_chord_progression, generate_drum_pattern, generate_melody
from src.ableton_control.track_manager import TrackManager
from src.ableton_control.transport import TransportController
from src.audio_analysis.loudness import measure_loudness, measure_rms
from src.audio_analysis.pitch import detect_key
from src.audio_analysis.rhythm import detect_tempo
from src.audio_analysis.spectrum import analyze_spectrum, get_frequency_balance
from src.plugin_intelligence.catalog import PluginCatalog
from src.plugin_intelligence.presets import PresetManager
from src.plugin_intelligence.recommender import PluginRecommender
from src.plugin_intelligence.scanner import VSTScanner
from src.plugin_intelligence.templates import GenreTemplates


def _make_file(path: Path, size_bytes: int = 1024) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\x00" * size_bytes)


def _make_mock_osc() -> AsyncMock:
    """Create a mock OSC client that returns plausible responses."""
    osc = AsyncMock()
    osc.send = AsyncMock()
    osc.query = AsyncMock(return_value=[0])
    return osc


def _make_sine_audio(freq: float = 440.0, duration: float = 2.0, sr: int = 44100) -> np.ndarray:
    """Generate a stereo sine wave test signal."""
    t = np.linspace(0, duration, int(sr * duration), endpoint=False, dtype=np.float32)
    mono = 0.5 * np.sin(2 * np.pi * freq * t)
    return np.column_stack([mono, mono])


# ======================================================================
# E2E Test 1: Ableton — create track → add clip → add notes → verify
# ======================================================================


@pytest.mark.asyncio
async def test_e2e_ableton_create_track_and_clip():
    """Mock Ableton pipeline: transport → track → clip → MIDI notes."""
    osc = _make_mock_osc()

    # Transport
    transport = TransportController(osc)
    await transport.set_tempo(100.0)
    osc.send.assert_any_call("/live/song/set/tempo", 100.0)

    # Track creation — create_midi_track queries num_tracks and returns num-1
    tracks = TrackManager(osc)
    osc.query.return_value = [3]  # num_tracks after creation
    idx = await tracks.create_midi_track(name="Synth Lead")
    assert idx == 2  # 3 - 1 = 2

    # Clip creation
    clips = ClipManager(osc)
    osc.query.return_value = [1]  # success
    result = await clips.create_midi_clip(track_id=2, scene_id=0, length_beats=16.0)
    assert result["track_id"] == 2
    assert result["scene_id"] == 0

    # Add MIDI notes
    notes = [
        {"pitch": 60, "time": 0.0, "duration": 1.0, "velocity": 100},
        {"pitch": 64, "time": 1.0, "duration": 1.0, "velocity": 90},
        {"pitch": 67, "time": 2.0, "duration": 1.0, "velocity": 95},
    ]
    await clips.add_notes_to_clip(track_id=2, scene_id=0, notes=notes)
    # Verify OSC calls were made
    assert osc.send.call_count >= 3


@pytest.mark.asyncio
async def test_e2e_ableton_midi_generation():
    """Generate MIDI patterns and verify they're valid for Ableton."""
    # Generate a chord progression (takes chord names, not key)
    chords = generate_chord_progression(chords=["Cm7", "Abmaj7", "Eb", "Bb"], bars=4, octave=4)
    assert len(chords) > 0
    for note in chords:
        assert 0 <= note["pitch"] <= 127
        assert note["duration"] > 0
        assert 0 <= note["velocity"] <= 127

    # Generate a drum pattern
    drums = generate_drum_pattern(style="basic", bars=2)
    assert len(drums) > 0
    for note in drums:
        assert 0 <= note["pitch"] <= 127

    # Generate a melody
    melody = generate_melody(key="C", scale="minor", bars=2, octave=5)
    assert len(melody) > 0


@pytest.mark.asyncio
async def test_e2e_ableton_full_session_setup():
    """Mock full session: set tempo → create multiple tracks."""
    osc = _make_mock_osc()
    transport = TransportController(osc)
    tracks = TrackManager(osc)

    # Set tempo for R&B
    await transport.set_tempo(95.0)
    await transport.set_time_signature(4, 4)

    # Create tracks for a session
    track_names = ["Drums", "808 Bass", "Pad", "Lead Synth", "Vocal"]
    for i, name in enumerate(track_names):
        osc.query.return_value = [i]
        await tracks.create_midi_track(name=name)

    # Verify we made 5 track creation calls
    track_create_calls = [
        c for c in osc.send.call_args_list
        if c[0][0] == "/live/song/create_midi_track"
    ]
    assert len(track_create_calls) == 5


# ======================================================================
# E2E Test 2: Audio — capture buffer → analyze spectrum → get LUFS
# ======================================================================


def test_e2e_audio_analyze_sine():
    """Full audio analysis pipeline on a synthetic sine wave."""
    sr = 44100
    audio = _make_sine_audio(freq=440.0, duration=2.0, sr=sr)

    # Spectrum analysis — returns frequencies + magnitudes_db
    spectrum = analyze_spectrum(audio, sr)
    assert "frequencies" in spectrum
    assert "magnitudes_db" in spectrum
    assert len(spectrum["frequencies"]) > 0

    # Find peak frequency from spectrum
    peak_idx = np.argmax(spectrum["magnitudes_db"])
    peak_freq = spectrum["frequencies"][peak_idx]
    assert 400 < peak_freq < 500  # should detect ~440Hz

    # Frequency balance
    balance = get_frequency_balance(audio, sr)
    assert "mid" in balance  # 440Hz is in the mid range

    # Key detection
    key_info = detect_key(audio, sr)
    assert "key" in key_info
    assert "confidence" in key_info


def test_e2e_audio_loudness_pipeline():
    """Loudness measurement pipeline on test audio."""
    sr = 44100
    audio = _make_sine_audio(freq=1000.0, duration=2.0, sr=sr)

    # Loudness
    loudness = measure_loudness(audio, sr)
    assert "integrated_lufs" in loudness
    assert loudness["integrated_lufs"] < 0  # should be negative

    # RMS
    rms = measure_rms(audio, sr)
    assert rms < 0  # dBFS, should be negative


def test_e2e_audio_tempo_detection():
    """Tempo detection on a rhythmic signal."""
    sr = 44100
    duration = 4.0
    # Create a click track at ~120 BPM (0.5s intervals)
    samples = int(sr * duration)
    audio = np.zeros(samples, dtype=np.float32)
    click_interval = int(sr * 0.5)  # 120 BPM
    for i in range(0, samples, click_interval):
        end = min(i + 200, samples)
        audio[i:end] = 0.8

    bpm = detect_tempo(audio, sr)
    assert isinstance(bpm, float)
    assert bpm > 0


def test_e2e_audio_full_pipeline():
    """Full pipeline: synthetic audio → spectrum + loudness + key."""
    sr = 44100
    # C major chord: C4(261) + E4(329) + G4(392)
    t = np.linspace(0, 2.0, sr * 2, endpoint=False, dtype=np.float32)
    chord = (
        0.3 * np.sin(2 * np.pi * 261.63 * t) +
        0.3 * np.sin(2 * np.pi * 329.63 * t) +
        0.3 * np.sin(2 * np.pi * 392.00 * t)
    )
    audio = np.column_stack([chord, chord])

    # All analysis steps should succeed
    spectrum = analyze_spectrum(audio, sr)
    assert spectrum is not None

    balance = get_frequency_balance(audio, sr)
    assert balance is not None

    loudness = measure_loudness(audio, sr)
    assert loudness["integrated_lufs"] < 0

    key_info = detect_key(audio, sr)
    assert key_info is not None


# ======================================================================
# E2E Test 3: Plugins — scan → catalog → find → recommend
# ======================================================================


def test_e2e_plugin_scan_to_catalog():
    """Full plugin pipeline: scan VSTs → import to catalog → search."""
    with tempfile.TemporaryDirectory() as tmp:
        # Create mock VST files
        vst2_dir = Path(tmp) / "VST2"
        _make_file(vst2_dir / "TestSynth.dll", 5 * 1024 * 1024)
        _make_file(vst2_dir / "Vital.dll", 3 * 1024 * 1024)
        _make_file(vst2_dir / "TestComp.dll", 2 * 1024 * 1024)

        vst3_dir = Path(tmp) / "VST3"
        vst3_dir.mkdir()
        bundle = vst3_dir / "FabFilter Pro-Q 3.vst3"
        bundle.mkdir()
        _make_file(bundle / "Contents" / "plugin.dll", 4 * 1024 * 1024)

        db_path = os.path.join(tmp, "test.db")
        scanner = VSTScanner(db_path=db_path)
        catalog = PluginCatalog(db_path=db_path)
        try:
            # Step 1: Scan
            vst2_results = scanner.scan_vst2([str(vst2_dir)])
            vst3_results = scanner.scan_vst3(str(vst3_dir))
            assert len(vst2_results) == 3
            assert len(vst3_results) == 1

            # Step 2: Import to catalog
            catalog.import_from_scanner(vst2_results + vst3_results)

            # Step 3: Search
            all_plugins = catalog.list_all_plugins()
            assert len(all_plugins) >= 4  # 3 VST2 + 1 VST3

            vital = catalog.find_plugin("Vital")
            assert len(vital) >= 1
        finally:
            scanner.close()
            catalog.close()


def test_e2e_plugin_scan_to_recommend():
    """Full pipeline: scan → catalog → recommend chain for task."""
    with tempfile.TemporaryDirectory() as tmp:
        vst_dir = Path(tmp) / "VST"
        _make_file(vst_dir / "FabFilter Pro-Q 3.dll", 1024)
        _make_file(vst_dir / "FabFilter Pro-C 2.dll", 1024)
        _make_file(vst_dir / "Valhalla VintageVerb.dll", 1024)
        _make_file(vst_dir / "Serum.dll", 1024)

        db_path = os.path.join(tmp, "test.db")
        scanner = VSTScanner(db_path=db_path)
        results = scanner.scan_vst2([str(vst_dir)])
        catalog = PluginCatalog(db_path=db_path)
        catalog.import_from_scanner(results)

        # Get available plugin names
        available = [p["name"] for p in catalog.list_all_plugins()]

        # Recommend vocal chain
        recommender = PluginRecommender()
        chain = recommender.suggest_chain("process vocals", available)
        assert len(chain) > 0

        # Check that some plugins are marked available
        available_steps = [s for s in chain if s["available"]]
        assert len(available_steps) > 0

        scanner.close()
        catalog.close()


def test_e2e_plugin_preset_workflow():
    """Full pipeline: scan → create .adg → list templates."""
    with tempfile.TemporaryDirectory() as tmp:
        # Scan VSTs
        vst_dir = Path(tmp) / "VST"
        _make_file(vst_dir / "TestSynth.dll", 1024)

        db_path = os.path.join(tmp, "test.db")
        output_dir = os.path.join(tmp, "presets_out")

        scanner = VSTScanner(db_path=db_path)
        results = scanner.scan_vst2([str(vst_dir)])
        assert len(results) == 1

        # Create .adg template for TestSynth
        presets = PresetManager(db_path=db_path, presets_output_dir=output_dir)
        adg_path = presets.create_adg_template("TestSynth", results[0]["path"], "vst2")
        assert os.path.exists(adg_path)

        # Verify .adg content
        content = presets.read_adg_template(adg_path)
        assert "TestSynth" in content

        # List templates
        templates = presets.list_adg_templates()
        assert len(templates) == 1

        scanner.close()
        presets.close()


def test_e2e_genre_session_plan():
    """Full pipeline: catalog plugins → get genre template → full session plan."""
    with tempfile.TemporaryDirectory() as tmp:
        vst_dir = Path(tmp) / "VST"
        for name in ["Serum", "Vital", "FabFilter Pro-Q 3", "FabFilter Pro-C 2",
                      "FabFilter Pro-L 2", "Valhalla VintageVerb", "XO"]:
            _make_file(vst_dir / f"{name}.dll", 1024)

        db_path = os.path.join(tmp, "test.db")
        scanner = VSTScanner(db_path=db_path)
        results = scanner.scan_vst2([str(vst_dir)])
        catalog = PluginCatalog(db_path=db_path)
        catalog.import_from_scanner(results)

        available = [p["name"] for p in catalog.list_all_plugins()]

        # Get full R&B session plan
        templates = GenreTemplates()
        plan = templates.get_full_session_plan("rnb_modern", available)
        assert plan is not None
        assert plan["genre"] == "Modern R&B / The Weeknd Style"
        assert len(plan["tracks"]) > 0
        assert len(plan["master_chain"]) > 0

        # Verify each track has a mixing chain
        for track in plan["tracks"]:
            assert "mixing_chain" in track

        # Verify mastering chain has limiter
        roles = [s["role"] for s in plan["master_chain"]]
        assert "limiter" in roles

        scanner.close()
        catalog.close()


def test_e2e_cross_module_problem_solving():
    """Full pipeline: audio analysis detects problem → recommender suggests fix."""
    sr = 44100
    # Create a "muddy" signal with excess low-mids
    t = np.linspace(0, 2.0, sr * 2, endpoint=False, dtype=np.float32)
    muddy = (
        0.8 * np.sin(2 * np.pi * 250 * t) +  # heavy 250Hz
        0.6 * np.sin(2 * np.pi * 300 * t) +  # heavy 300Hz
        0.1 * np.sin(2 * np.pi * 5000 * t)   # weak highs
    )
    audio = np.column_stack([muddy, muddy])

    # Step 1: Analyze
    balance = get_frequency_balance(audio, sr)
    assert balance is not None

    # Step 2: Recommend fix based on analysis
    recommender = PluginRecommender()
    chain = recommender.suggest_for_problem("too muddy, needs EQ cleanup")
    assert len(chain) > 0
    roles = {s["role"] for s in chain}
    assert "eq" in roles
