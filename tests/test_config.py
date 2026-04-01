"""Tests for shared config module."""

import os
import tempfile

from src.shared.config import AbletonOSCConfig, AppConfig, load_config


def test_default_config():
    """Default config has sensible values."""
    cfg = AppConfig()
    assert cfg.osc.host == "127.0.0.1"
    assert cfg.osc.send_port == 11000
    assert cfg.osc.recv_port == 11001
    assert cfg.audio.sample_rate == 44100
    assert cfg.audio.max_capture_seconds == 30
    assert len(cfg.plugins.vst2_paths) > 0


def test_load_config_from_env_file():
    """load_config reads values from .env file."""
    # Clear any env vars left by prior tests (e.g. load_dotenv from real .env)
    for key in [
        "ABLETON_OSC_HOST", "ABLETON_OSC_SEND_PORT", "ABLETON_OSC_RECV_PORT",
        "AUDIO_DEVICE", "SAMPLE_RATE", "VST2_PATHS", "VST3_PATH",
        "ABLETON_USER_LIBRARY", "PLUGIN_DB_PATH",
    ]:
        os.environ.pop(key, None)

    env_content = (
        "ABLETON_OSC_HOST=192.168.1.100\n"
        "ABLETON_OSC_SEND_PORT=12000\n"
        "ABLETON_OSC_RECV_PORT=12001\n"
        "AUDIO_DEVICE=Test Device\n"
        "SAMPLE_RATE=48000\n"
        "VST2_PATHS=D:/plugins;E:/more_plugins\n"
        "VST3_PATH=D:/vst3\n"
        "ABLETON_USER_LIBRARY=D:/ableton/library\n"
        "PLUGIN_DB_PATH=test.sqlite\n"
    )
    with tempfile.NamedTemporaryFile(mode="w", suffix=".env", delete=False) as f:
        f.write(env_content)
        env_path = f.name

    try:
        cfg = load_config(env_path=env_path)
        assert cfg.osc.host == "192.168.1.100"
        assert cfg.osc.send_port == 12000
        assert cfg.osc.recv_port == 12001
        assert cfg.audio.device_name == "Test Device"
        assert cfg.audio.sample_rate == 48000
        assert cfg.plugins.vst2_paths == ["D:/plugins", "E:/more_plugins"]
        assert cfg.plugins.vst3_path == "D:/vst3"
        assert cfg.plugins.db_path == "test.sqlite"
    finally:
        os.unlink(env_path)
        # Clean up env vars set by load_dotenv
        for key in [
            "ABLETON_OSC_HOST", "ABLETON_OSC_SEND_PORT", "ABLETON_OSC_RECV_PORT",
            "AUDIO_DEVICE", "SAMPLE_RATE", "VST2_PATHS", "VST3_PATH",
            "ABLETON_USER_LIBRARY", "PLUGIN_DB_PATH",
        ]:
            os.environ.pop(key, None)


def test_load_config_defaults_without_env():
    """load_config returns defaults when no env vars are set."""
    # Clear any existing env vars
    keys = [
        "ABLETON_OSC_HOST", "ABLETON_OSC_SEND_PORT", "ABLETON_OSC_RECV_PORT",
        "AUDIO_DEVICE", "SAMPLE_RATE", "VST2_PATHS", "VST3_PATH",
        "ABLETON_USER_LIBRARY", "PLUGIN_DB_PATH",
    ]
    saved = {}
    for key in keys:
        if key in os.environ:
            saved[key] = os.environ.pop(key)

    try:
        # Use a nonexistent .env so nothing is loaded
        cfg = load_config(env_path="/nonexistent/.env.test")
        assert cfg.osc.host == "127.0.0.1"
        assert cfg.osc.send_port == 11000
        assert cfg.audio.sample_rate == 44100
    finally:
        os.environ.update(saved)


def test_osc_config_dataclass():
    """AbletonOSCConfig fields are correct types."""
    osc = AbletonOSCConfig(host="10.0.0.1", send_port=9000, recv_port=9001, timeout=5.0)
    assert isinstance(osc.host, str)
    assert isinstance(osc.send_port, int)
    assert isinstance(osc.timeout, float)


def test_vst2_paths_semicolon_split():
    """VST2 paths split correctly on semicolons."""
    os.environ["VST2_PATHS"] = "A:/path1;B:/path2;C:/path3"
    try:
        cfg = load_config(env_path="/nonexistent/.env.test")
        assert cfg.plugins.vst2_paths == ["A:/path1", "B:/path2", "C:/path3"]
    finally:
        os.environ.pop("VST2_PATHS", None)
