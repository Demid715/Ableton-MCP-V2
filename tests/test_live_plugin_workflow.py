"""Live Plugin Workflow Tests — requires running Ableton with AbletonMCP.

Full autonomous workflow:
  1. Create MIDI track
  2. Load VST plugin via Browser API
  3. Read full parameters (get_parameters_full)
  4. Read Configure mode parameters
  5. Modify specific parameters (set_device_parameter)
  6. Verify changes took effect (read back)
  7. Load a native instrument and configure it
  8. Add VST audio effects and tweak their params
  9. Cleanup: delete created tracks
 10. Search Sound Catalog for presets → verify results
 11. Full autonomous: catalog search → load plugin → configure for genre

NOTE: Native Ableton effects (EQ Eight, Compressor, Reverb) are NOT available
through the Browser API in Ableton Live 11. Only VST/AU plugins and native
instruments (Wavetable, Operator, etc.) are loadable. This is an AbletonOSC
limitation, not our bug.

PREREQUISITE for VST parameter access:
  Options.txt must contain: -_PluginAutoPopulateThreshold=128
  Location: %APPDATA%/Ableton/Live 11.0.2/Preferences/Options.txt
  Without this, VST plugins only expose "Device On" (1 param).

These tests talk to a REAL Ableton session. Run only when Ableton is open
with AbletonOSC (M4L) on the Master track.
"""

import asyncio
import time
from typing import Any

import pytest

from src.ableton_control.browser_manager import BrowserManager
from src.ableton_control.device_manager import DeviceManager
from src.ableton_control.osc_client import AbletonOSCClient
from src.ableton_control.track_manager import TrackManager
from src.shared.config import AbletonOSCConfig


# ── Fixtures ─────────────────────────────────────────────────────


@pytest.fixture(scope="module")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="module")
def client(event_loop):
    config = AbletonOSCConfig(
        host="127.0.0.1", send_port=11000, recv_port=11001, timeout=10.0,
    )
    osc = AbletonOSCClient(config=config)

    connected = event_loop.run_until_complete(osc.is_connected())
    if not connected:
        pytest.skip("Ableton not running or AbletonOSC not loaded")

    yield osc
    event_loop.run_until_complete(osc.stop())


@pytest.fixture(scope="module")
def tracks(client):
    return TrackManager(client)


@pytest.fixture(scope="module")
def devices(client):
    return DeviceManager(client)


@pytest.fixture(scope="module")
def browser(client):
    return BrowserManager(client)


def _run(event_loop, coro):
    return event_loop.run_until_complete(coro)


def _wait(seconds: float = 0.5):
    """Brief wait for Ableton to process changes."""
    time.sleep(seconds)


def _run_retry(event_loop, coro_fn, retries: int = 3, delay: float = 2.0):
    """Run an async operation with retries on TimeoutError.

    coro_fn must be a callable that returns a new coroutine each call.
    """
    for attempt in range(retries):
        try:
            return event_loop.run_until_complete(coro_fn())
        except TimeoutError:
            if attempt < retries - 1:
                time.sleep(delay)
            else:
                raise


def _find_continuous_param(params: list[dict], skip_first: int = 1) -> dict | None:
    """Find a non-quantized parameter with 0-1 range, suitable for testing."""
    for p in params[skip_first:]:
        if (
            not p.get("is_quantized", True)
            and p.get("min", 0) == 0.0
            and p.get("max", 1) == 1.0
        ):
            return p
    return None


# ═══════════════════════════════════════════════════════════════════
# TEST 1: Full VST Plugin Workflow (Serum)
# ═══════════════════════════════════════════════════════════════════


class TestVSTPluginWorkflow:
    """Create track → load Serum → read params → modify → verify."""

    @pytest.fixture(autouse=True, scope="class")
    def setup_track(self, event_loop, tracks, browser, request):
        """Create a MIDI track and load Serum onto it."""
        track_idx = _run(event_loop, tracks.create_midi_track(name="Test-VST-Serum"))
        _wait(1.0)
        request.cls.track_id = track_idx

        result = _run(event_loop, browser.load_plugin(track_idx, "Serum"))
        assert result.get("status") == "ok", f"Failed to load Serum: {result}"
        _wait(2.0)  # VST needs time to initialize

        yield
        _run(event_loop, tracks.delete_track(track_idx))

    def test_serum_loaded_on_track(self, event_loop, devices):
        """Serum should appear as PluginDevice on the track."""
        full = _run(event_loop, devices.get_parameters_full(self.track_id, 0))
        assert full.get("class_name") == "PluginDevice", (
            f"Expected PluginDevice, got {full.get('class_name')}"
        )
        assert "Serum" in full.get("device_name", ""), (
            f"Expected Serum in name, got {full.get('device_name')}"
        )

    def test_serum_has_parameters(self, event_loop, devices):
        """Serum must expose parameters (at least Device On)."""
        full = _run(event_loop, devices.get_parameters_full(self.track_id, 0))
        assert full["param_count"] >= 1, f"No params: {full}"
        assert full["parameters"][0]["name"] == "Device On"

    def test_serum_is_plugin_in_configure(self, event_loop, devices):
        """Configure mode must identify Serum as a plugin."""
        cfg = _run(event_loop, devices.get_configure_list(self.track_id, 0))
        assert cfg.get("is_plugin") is True
        assert cfg.get("configured_count", 0) >= 1

    def test_read_configure_parameters(self, event_loop, devices):
        """Can read all Configure mode parameter names and values."""
        cfg = _run(event_loop, devices.get_configure_list(self.track_id, 0))
        params = cfg.get("parameters", [])
        assert len(params) >= 1, "No configure parameters"
        for p in params:
            assert "name" in p, f"Parameter missing name: {p}"
            assert "value" in p, f"Parameter missing value: {p}"

    def test_modify_parameter_and_verify(self, event_loop, devices):
        """Toggle Device On (0→1) to prove set_device_parameter works on Serum.

        Serum in Configure mode may only expose quantized parameters.
        We use Device On (param 0) which is always present: toggle off→verify→restore.
        """
        full = _run(event_loop, devices.get_parameters_full(self.track_id, 0))
        params = full["parameters"]

        # First try a continuous param (ideal case)
        target = _find_continuous_param(params)
        if target is not None:
            param_id = target["id"]
            old_value = target["value"]
            new_value = 0.75 if old_value < 0.5 else 0.25

            _run(event_loop, devices.set_device_parameter(
                self.track_id, 0, param_id, new_value,
            ))
            _wait(0.5)

            full_after = _run(event_loop, devices.get_parameters_full(self.track_id, 0))
            actual = full_after["parameters"][param_id]["value"]
            assert abs(actual - new_value) < 0.05, (
                f"Param '{target['name']}' (id={param_id}): "
                f"set {new_value}, got back {actual}"
            )
            # Restore
            _run(event_loop, devices.set_device_parameter(
                self.track_id, 0, param_id, old_value,
            ))
            return

        # Fallback: toggle Device On (param 0) — always available on any device
        device_on = params[0]
        assert device_on["name"] == "Device On", (
            f"Expected param 0 to be 'Device On', got '{device_on['name']}'"
        )
        assert device_on["value"] == 1.0, "Device On should be enabled initially"

        # Disable device
        _run(event_loop, devices.set_device_parameter(self.track_id, 0, 0, 0.0))
        _wait(0.5)

        full_after = _run(event_loop, devices.get_parameters_full(self.track_id, 0))
        assert full_after["parameters"][0]["value"] == 0.0, (
            f"Device On should be 0.0 after disable, got {full_after['parameters'][0]['value']}"
        )

        # Re-enable device (restore)
        _run(event_loop, devices.set_device_parameter(self.track_id, 0, 0, 1.0))
        _wait(0.3)

        full_restored = _run(event_loop, devices.get_parameters_full(self.track_id, 0))
        assert full_restored["parameters"][0]["value"] == 1.0, (
            "Device On was not restored to 1.0"
        )


# ═══════════════════════════════════════════════════════════════════
# TEST 2: Native Instrument Workflow (Wavetable)
# ═══════════════════════════════════════════════════════════════════


class TestNativeInstrumentWorkflow:
    """Create track → load Wavetable → read params → modify → verify."""

    @pytest.fixture(autouse=True, scope="class")
    def setup_track(self, event_loop, tracks, browser, request):
        track_idx = _run(event_loop, tracks.create_midi_track(name="Test-Native-WT"))
        _wait(1.0)
        request.cls.track_id = track_idx

        result = _run(event_loop, browser.load_plugin(track_idx, "Wavetable"))
        assert result.get("status") == "ok", f"Failed to load Wavetable: {result}"
        _wait(1.0)

        yield
        _run(event_loop, tracks.delete_track(track_idx))

    def test_wavetable_loaded(self, event_loop, devices):
        full = _run(event_loop, devices.get_parameters_full(self.track_id, 0))
        class_name = full.get("class_name", "")
        assert class_name == "InstrumentVector", (
            f"Expected InstrumentVector, got {class_name}"
        )

    def test_wavetable_many_parameters(self, event_loop, devices):
        """Native instruments expose many parameters (80+)."""
        full = _run(event_loop, devices.get_parameters_full(self.track_id, 0))
        assert full["param_count"] >= 80, (
            f"Expected 80+ params, got {full['param_count']}"
        )

    def test_wavetable_is_not_plugin(self, event_loop, devices):
        cfg = _run(event_loop, devices.get_configure_list(self.track_id, 0))
        assert cfg.get("is_plugin") is False

    def test_modify_wavetable_parameter(self, event_loop, devices):
        """Modify a 0-1 range Wavetable parameter and verify."""
        full = _run(event_loop, devices.get_parameters_full(self.track_id, 0))

        # Find a continuous param (0-1 range) — e.g., Osc 1 Pos, Osc 1 Gain, etc.
        target = _find_continuous_param(full["parameters"])
        assert target is not None, "No continuous 0-1 parameter found"

        param_id = target["id"]
        old_value = target["value"]
        new_value = 0.3 if old_value > 0.5 else 0.8

        _run(event_loop, devices.set_device_parameter(
            self.track_id, 0, param_id, new_value,
        ))
        _wait(0.3)

        full_after = _run(event_loop, devices.get_parameters_full(self.track_id, 0))
        actual = full_after["parameters"][param_id]["value"]
        assert abs(actual - new_value) < 0.05, (
            f"Param '{target['name']}': set {new_value}, got {actual}"
        )

        # Restore
        _run(event_loop, devices.set_device_parameter(
            self.track_id, 0, param_id, old_value,
        ))

    def test_modify_multiple_params_for_dark_sound(self, event_loop, devices):
        """Set multiple Wavetable params to create a 'dark pad' configuration."""
        full = _run(event_loop, devices.get_parameters_full(self.track_id, 0))
        params = full["parameters"]

        # Collect params we'll modify and their original values
        modifications: list[tuple[int, str, float, float]] = []  # (id, name, old, new)

        for p in params:
            name = p["name"].lower()
            if p.get("is_quantized"):
                continue
            if p.get("min", 0) != 0.0 or p.get("max", 1) != 1.0:
                continue

            # Osc position → set to 0.6 for richer harmonics
            if "osc 1 pos" == name:
                modifications.append((p["id"], p["name"], p["value"], 0.6))
            # Osc Gain → set to 0.7
            elif "osc 1 gain" == name:
                modifications.append((p["id"], p["name"], p["value"], 0.7))
            # Filter cutoff-like params → lower for darker sound
            elif "filter" in name and "freq" in name:
                modifications.append((p["id"], p["name"], p["value"], 0.25))

        assert len(modifications) >= 1, "No suitable params found for dark sound config"

        # Apply all changes
        for param_id, _, _, new_val in modifications:
            _run(event_loop, devices.set_device_parameter(
                self.track_id, 0, param_id, new_val,
            ))
        _wait(0.5)

        # Verify all changes
        full_after = _run(event_loop, devices.get_parameters_full(self.track_id, 0))
        for param_id, name, _, expected in modifications:
            actual = full_after["parameters"][param_id]["value"]
            assert abs(actual - expected) < 0.05, (
                f"Param '{name}': set {expected}, got {actual}"
            )

        # Restore all
        for param_id, _, old_val, _ in modifications:
            _run(event_loop, devices.set_device_parameter(
                self.track_id, 0, param_id, old_val,
            ))


# ═══════════════════════════════════════════════════════════════════
# TEST 3: VST Audio Effect Chain Workflow
# ═══════════════════════════════════════════════════════════════════


class TestVSTEffectChainWorkflow:
    """Create track → load instrument → add VST effects → configure."""

    @pytest.fixture(autouse=True, scope="class")
    def setup_track(self, event_loop, tracks, browser, request):
        track_idx = _run(event_loop, tracks.create_midi_track(name="Test-FX-Chain"))
        _wait(1.0)
        request.cls.track_id = track_idx

        # Load Wavetable as base instrument
        _run(event_loop, browser.load_plugin(track_idx, "Wavetable"))
        _wait(1.0)

        yield
        _run(event_loop, tracks.delete_track(track_idx))

    def test_add_vst_effect_and_configure(self, event_loop, devices, browser):
        """Load a VST effect → read params → modify → verify."""
        # Search for an available VST effect
        results = _run(event_loop, browser.search("SerumFX"))
        if not results:
            results = _run(event_loop, browser.search("kHs"))
        if not results:
            pytest.skip("No VST effects found in browser")

        effect_name = results[0]["name"]

        # Load effect — VSTs need extra time to initialize
        result = _run(event_loop, browser.load_plugin(self.track_id, effect_name))
        assert result.get("status") == "ok", f"Failed to load {effect_name}: {result}"
        _wait(4.0)  # VST effects need more init time

        # Should now have 2+ devices (instrument + effect)
        device_list = _run(event_loop, devices.list_track_devices(self.track_id))
        # Filter out broken/ghost devices (timeout in name = unreachable)
        valid_devices = [d for d in device_list if "timeout" not in d["name"]]
        assert len(valid_devices) >= 2, f"Expected 2+ valid devices, got {valid_devices}"

        # Get the effect's device_id (last valid device)
        fx_device_id = valid_devices[-1]["id"]

        # Read effect parameters
        full = _run(event_loop, devices.get_parameters_full(self.track_id, fx_device_id))
        assert full["param_count"] >= 1, f"{effect_name} has no params"

        # Modify a param if possible
        target = _find_continuous_param(full["parameters"])
        if target:
            old_val = target["value"]
            new_val = 0.6 if old_val < 0.4 else 0.2
            _run(event_loop, devices.set_device_parameter(
                self.track_id, fx_device_id, target["id"], new_val,
            ))
            _wait(0.3)

            full_after = _run(event_loop, devices.get_parameters_full(
                self.track_id, fx_device_id,
            ))
            actual = full_after["parameters"][target["id"]]["value"]
            assert abs(actual - new_val) < 0.05, (
                f"{effect_name} param '{target['name']}': set {new_val}, got {actual}"
            )
            # Restore
            _run(event_loop, devices.set_device_parameter(
                self.track_id, fx_device_id, target["id"], old_val,
            ))

    def test_multi_device_chain_all_have_params(self, event_loop, devices):
        """Every valid device in the chain must have readable parameters."""
        device_list = _run(event_loop, devices.list_track_devices(self.track_id))
        valid_devices = [d for d in device_list if "timeout" not in d["name"]]
        assert len(valid_devices) >= 1

        for d in valid_devices:
            full = _run(event_loop, devices.get_parameters_full(
                self.track_id, d["id"],
            ))
            assert full["param_count"] >= 1, (
                f"Device '{d['name']}' has no parameters"
            )


# ═══════════════════════════════════════════════════════════════════
# TEST 4: Full Autonomous Workflow — Sound Design from Scratch
# ═══════════════════════════════════════════════════════════════════


class TestAutonomousSoundDesign:
    """End-to-end: create track → load plugin → configure for dark pad sound."""

    @pytest.fixture(autouse=True, scope="class")
    def setup_track(self, event_loop, tracks, request):
        track_idx = _run(event_loop, tracks.create_midi_track(name="Test-Autonomous"))
        _wait(1.0)
        request.cls.track_id = track_idx
        yield
        _run(event_loop, tracks.delete_track(track_idx))

    def test_autonomous_dark_pad_setup(self, event_loop, browser, devices):
        """Full autonomous workflow: load Wavetable → configure dark pad."""
        # Step 1: Load instrument
        result = _run(event_loop, browser.load_plugin(self.track_id, "Wavetable"))
        assert result.get("status") == "ok"
        _wait(1.5)

        # Step 2: Read all parameters
        full = _run(event_loop, devices.get_parameters_full(self.track_id, 0))
        assert full["param_count"] >= 80
        params = full["parameters"]

        # Step 3: Configure for dark pad — modify only 0-1 range params
        modified: list[tuple[int, str, float, float]] = []
        for p in params:
            name = p["name"]
            name_lower = name.lower()
            if p.get("is_quantized") or p.get("min", 0) != 0.0 or p.get("max", 1) != 1.0:
                continue

            new_val = None
            if "filter" in name_lower and "freq" in name_lower:
                new_val = 0.25  # Low cutoff → dark
            elif "filter" in name_lower and "res" in name_lower:
                new_val = 0.35  # Slight resonance
            elif name_lower == "osc 1 pos":
                new_val = 0.5

            if new_val is not None:
                modified.append((p["id"], name, p["value"], new_val))
                _run(event_loop, devices.set_device_parameter(
                    self.track_id, 0, p["id"], new_val,
                ))

        _wait(0.5)
        assert len(modified) >= 1, "No modifiable params found"

        # Step 4: Verify changes
        full_after = _run(event_loop, devices.get_parameters_full(self.track_id, 0))
        for param_id, name, _, expected in modified:
            actual = full_after["parameters"][param_id]["value"]
            assert abs(actual - expected) < 0.05, (
                f"Param '{name}': set {expected}, got {actual}"
            )

        # Step 5: Verify Device On untouched
        assert full_after["parameters"][0]["value"] == 1.0

        # Restore all
        for param_id, _, old_val, _ in modified:
            _run(event_loop, devices.set_device_parameter(
                self.track_id, 0, param_id, old_val,
            ))

    def test_autonomous_add_vst_effect(self, event_loop, browser, devices):
        """After instrument, add a VST effect and verify chain works."""
        # Try SerumFX or any available VST effect
        for search_term in ["SerumFX", "kHs", "FabFilter", "OTT"]:
            results = _run(event_loop, browser.search(search_term))
            if results:
                break

        if not results:
            pytest.skip("No VST effects available")

        effect_name = results[0]["name"]
        result = _run(event_loop, browser.load_plugin(self.track_id, effect_name))
        assert result.get("status") == "ok", f"Failed to load {effect_name}"
        _wait(4.0)  # VST needs init time

        # Verify chain has 2+ valid devices
        device_list = _run(event_loop, devices.list_track_devices(self.track_id))
        valid_devices = [d for d in device_list if "timeout" not in d["name"]]
        assert len(valid_devices) >= 2, (
            f"Expected 2+ valid devices, got {[d['name'] for d in valid_devices]}"
        )

        # All valid devices should have readable parameters
        for d in valid_devices:
            full = _run(event_loop, devices.get_parameters_full(
                self.track_id, d["id"],
            ))
            assert full["param_count"] >= 1, f"Device '{d['name']}' has no params"


# ═══════════════════════════════════════════════════════════════════
# TEST 5: Sound Catalog Search — presets must be findable
# ═══════════════════════════════════════════════════════════════════


class TestSoundCatalogSearch:
    """Verify Sound Catalog returns results for key plugins."""

    # Plugin names here must match ChromaDB metadata (full names, not vendor prefixes).
    # FabFilter excluded: only 14 presets (1 per plugin) — effects, not preset-rich synths.
    PLUGINS_WITH_PRESETS = [
        ("Serum", "bass"),
        ("Serum", "pad"),
        ("Serum", "lead"),
        ("Omnisphere", "pad"),
        ("Omnisphere", "bass"),
        ("Diva", "lead"),
        ("Valhalla", "reverb"),
        ("Soundtoys", None),       # Soundtoys presets use 'fx' category
    ]

    @pytest.fixture(autouse=True, scope="class")
    def setup_catalog(self, request):
        from src.sound_catalog.search import search_sound

        request.cls.search_sound = staticmethod(search_sound)

    def test_catalog_has_records(self):
        """ChromaDB must have >60K indexed presets."""
        from src.sound_catalog.db import SoundCatalogDB

        db = SoundCatalogDB()
        count = db.count()
        assert count >= 60000, (
            f"Sound Catalog only has {count} records — expected 60K+. "
            f"Run index_presets_to_catalog() to reindex."
        )

    @pytest.mark.parametrize("plugin,category", PLUGINS_WITH_PRESETS)
    def test_search_returns_results(self, plugin, category):
        """search_sound must return results for each key plugin."""
        query = f"dark {category}" if category else f"dark sound"
        results = self.search_sound(query, plugin=plugin, category=category, n_results=3)
        assert len(results) >= 1, (
            f"Sound Catalog returned 0 results for plugin='{plugin}', "
            f"query='{query}', category={category}. Presets not indexed for this plugin!"
        )
        # Verify result has correct plugin (prefix/contains match)
        plugin_lower = plugin.lower()
        for r in results:
            assert plugin_lower in r.get("plugin", "").lower(), (
                f"Expected plugin containing '{plugin}', got '{r.get('plugin')}'"
            )

    def test_serum_categories_covered(self):
        """Serum must have presets in bass, pad, lead, fx categories."""
        categories_found = set()
        for cat in ["bass", "pad", "lead", "fx"]:
            results = self.search_sound(cat, plugin="Serum", n_results=3)
            if results:
                categories_found.add(cat)
        assert len(categories_found) >= 3, (
            f"Serum only covers {categories_found} categories — "
            f"expected at least 3 of [bass, pad, lead, fx]"
        )

    def test_search_descriptions_not_empty(self):
        """Preset descriptions must be non-empty."""
        results = self.search_sound("warm pad", n_results=5)
        assert len(results) >= 1
        for r in results:
            desc = r.get("description", "")
            assert len(desc) > 5, f"Preset '{r.get('name')}' has empty description"


# ═══════════════════════════════════════════════════════════════════
# TEST 6: VST Auto-Populate Parameters (requires Options.txt)
# ═══════════════════════════════════════════════════════════════════


class TestVSTAutoPopulateParams:
    """After PluginAutoPopulateThreshold=128, VST must expose >1 param.

    PREREQUISITE: Options.txt with -_PluginAutoPopulateThreshold=128
    and Ableton restarted after creating it.
    """

    @pytest.fixture(autouse=True, scope="class")
    def setup_track(self, event_loop, tracks, browser, request):
        track_idx = _run(event_loop, tracks.create_midi_track(name="Test-AutoPop"))
        _wait(1.0)
        request.cls.track_id = track_idx

        result = _run(event_loop, browser.load_plugin(track_idx, "Serum"))
        assert result.get("status") == "ok", f"Failed to load Serum: {result}"
        _wait(2.0)

        yield
        _run(event_loop, tracks.delete_track(track_idx))

    def test_serum_has_multiple_params(self, event_loop, devices):
        """With AutoPopulate, Serum must expose >1 parameter."""
        full = _run(event_loop, devices.get_parameters_full(self.track_id, 0))
        param_count = full["param_count"]
        assert param_count > 1, (
            f"Serum only has {param_count} param(s). "
            f"Options.txt must contain -_PluginAutoPopulateThreshold=128 "
            f"and Ableton must be restarted."
        )

    def test_serum_continuous_param_exists(self, event_loop, devices):
        """With AutoPopulate, Serum must have non-quantized continuous params."""
        full = _run(event_loop, devices.get_parameters_full(self.track_id, 0))
        params = full["parameters"]
        continuous = [
            p for p in params[1:]  # skip Device On
            if not p.get("is_quantized", True)
        ]
        assert len(continuous) >= 1, (
            f"No continuous params found in Serum ({full['param_count']} total). "
            f"All params are quantized — AutoPopulate may not be active."
        )

    def test_modify_serum_continuous_param(self, event_loop, devices):
        """Set a continuous Serum parameter and verify it changed."""
        full = _run(event_loop, devices.get_parameters_full(self.track_id, 0))
        target = _find_continuous_param(full["parameters"])
        if target is None:
            # Fallback: try any non-Device-On param
            for p in full["parameters"][1:]:
                if p.get("min", 0) != p.get("max", 1):  # has a range
                    target = p
                    break

        assert target is not None, (
            f"No modifiable param found in Serum ({full['param_count']} params). "
            f"AutoPopulate may not be working."
        )

        param_id = target["id"]
        old_value = target["value"]
        pmin, pmax = target.get("min", 0.0), target.get("max", 1.0)
        mid = (pmin + pmax) / 2
        new_value = pmin + (pmax - pmin) * 0.25 if old_value > mid else pmin + (pmax - pmin) * 0.75

        _run(event_loop, devices.set_device_parameter(
            self.track_id, 0, param_id, new_value,
        ))
        _wait(0.5)

        full_after = _run(event_loop, devices.get_parameters_full(self.track_id, 0))
        actual = full_after["parameters"][param_id]["value"]
        tolerance = (pmax - pmin) * 0.05
        assert abs(actual - new_value) < tolerance, (
            f"Param '{target['name']}' (id={param_id}): "
            f"set {new_value:.3f}, got back {actual:.3f}"
        )

        # Restore
        _run(event_loop, devices.set_device_parameter(
            self.track_id, 0, param_id, old_value,
        ))


# ═══════════════════════════════════════════════════════════════════
# TEST 7: Full Autonomous Workflow — Catalog → Plugin → Configure
# ═══════════════════════════════════════════════════════════════════


class TestFullAutonomousVSTWorkflow:
    """End-to-end: search catalog → find preset → load plugin → tweak params."""

    @pytest.fixture(autouse=True, scope="class")
    def setup_track(self, event_loop, tracks, request):
        track_idx = _run(event_loop, tracks.create_midi_track(name="Test-Full-Auto"))
        _wait(1.0)
        request.cls.track_id = track_idx
        yield
        _run(event_loop, tracks.delete_track(track_idx))

    def test_catalog_to_plugin_workflow(self, event_loop, browser, devices):
        """Full workflow: search → load → read → modify → verify."""
        from src.sound_catalog.search import search_sound

        # Step 1: Search catalog for a dark bass preset
        results = search_sound("dark bass synth", n_results=5)
        assert len(results) >= 1, "Sound Catalog returned no results for 'dark bass synth'"

        # Find a preset from a plugin we can load (Serum or native)
        loadable_plugins = {"Serum", "Serum_x64"}
        chosen = None
        for r in results:
            if r.get("plugin") in loadable_plugins:
                chosen = r
                break

        # Step 2: Load the plugin
        if chosen:
            plugin_name = "Serum"
        else:
            # Fallback to Wavetable (always available)
            plugin_name = "Wavetable"

        result = _run(event_loop, browser.load_plugin(self.track_id, plugin_name))
        assert result.get("status") == "ok", f"Failed to load {plugin_name}"
        _wait(2.0)

        # Step 3: Read parameters
        full = _run(event_loop, devices.get_parameters_full(self.track_id, 0))
        assert full["param_count"] >= 1, f"{plugin_name} has no parameters"

        # Step 4: Modify a parameter (if available beyond Device On)
        target = _find_continuous_param(full["parameters"])
        if target:
            old_val = target["value"]
            new_val = 0.3 if old_val > 0.5 else 0.7
            _run(event_loop, devices.set_device_parameter(
                self.track_id, 0, target["id"], new_val,
            ))
            _wait(0.3)

            # Step 5: Verify
            full_after = _run(event_loop, devices.get_parameters_full(self.track_id, 0))
            actual = full_after["parameters"][target["id"]]["value"]
            assert abs(actual - new_val) < 0.05, (
                f"Param '{target['name']}': set {new_val}, got {actual}"
            )

            # Restore
            _run(event_loop, devices.set_device_parameter(
                self.track_id, 0, target["id"], old_val,
            ))
        else:
            # No continuous param — verify at least Device On toggle works
            _run(event_loop, devices.set_device_parameter(self.track_id, 0, 0, 0.0))
            _wait(0.3)
            full_after = _run(event_loop, devices.get_parameters_full(self.track_id, 0))
            assert full_after["parameters"][0]["value"] == 0.0
            _run(event_loop, devices.set_device_parameter(self.track_id, 0, 0, 1.0))

    def test_catalog_search_consistency(self, event_loop, devices):
        """Catalog search must return plugin names matching indexed presets."""
        from src.sound_catalog.search import search_sound

        # Multiple queries should return diverse results
        queries = ["warm pad", "aggressive bass", "bright lead", "dark reverb"]
        all_plugins = set()
        for q in queries:
            results = search_sound(q, n_results=3)
            for r in results:
                all_plugins.add(r.get("plugin", "unknown"))

        assert len(all_plugins) >= 3, (
            f"Only {len(all_plugins)} unique plugins across 4 queries: {all_plugins}. "
            f"Expected diversity from 600+ indexed plugins."
        )
