"""Configuration loader from environment variables."""

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv


@dataclass
class AbletonOSCConfig:
    """AbletonOSC connection settings."""

    host: str = "127.0.0.1"
    send_port: int = 11000
    recv_port: int = 11001
    timeout: float = 2.0


@dataclass
class AudioConfig:
    """Audio capture settings."""

    device_name: str = "Voicemeeter Out B1 (VB-Audio Voicemeeter VAIO)"
    sample_rate: int = 44100
    max_capture_seconds: int = 30


@dataclass
class PluginConfig:
    """Plugin paths and database settings."""

    vst2_paths: list[str] = field(default_factory=lambda: [
        "C:/Program Files/VSTPlugins",
        "C:/Program Files/Steinberg/VSTPlugins",
        "C:/Program Files/Common Files/VST2",
    ])
    vst3_path: str = "C:/Program Files/Common Files/VST3"
    ableton_user_library: str = "C:/Users/Demid/Documents/Ableton/User Library"
    db_path: str = "data/plugin_db.sqlite"
    preset_paths: list[str] = field(default_factory=lambda: [
        "C:/Users/Demid/Documents/VST3 Presets",
        "C:/Users/Demid/Documents/Xfer",
        "C:/ProgramData/Camel Audio",
        "C:/ProgramData/KiloHearts",
    ])


@dataclass
class AppConfig:
    """Root configuration combining all sub-configs."""

    osc: AbletonOSCConfig = field(default_factory=AbletonOSCConfig)
    audio: AudioConfig = field(default_factory=AudioConfig)
    plugins: PluginConfig = field(default_factory=PluginConfig)


def load_config(env_path: str | Path | None = None) -> AppConfig:
    """Load configuration from environment variables with defaults.

    Args:
        env_path: Optional path to .env file. If None, searches current/parent dirs.

    Returns:
        AppConfig with all settings loaded.
    """
    if env_path:
        load_dotenv(dotenv_path=str(env_path))
    else:
        load_dotenv()

    osc = AbletonOSCConfig(
        host=os.getenv("ABLETON_OSC_HOST", "127.0.0.1"),
        send_port=int(os.getenv("ABLETON_OSC_SEND_PORT", "11000")),
        recv_port=int(os.getenv("ABLETON_OSC_RECV_PORT", "11001")),
    )

    audio = AudioConfig(
        device_name=os.getenv("AUDIO_DEVICE", "Voicemeeter Out B1 (VB-Audio Voicemeeter VAIO)"),
        sample_rate=int(os.getenv("SAMPLE_RATE", "44100")),
    )

    vst2_raw = os.getenv("VST2_PATHS", "")
    vst2_paths = [p.strip() for p in vst2_raw.split(";") if p.strip()] if vst2_raw else PluginConfig().vst2_paths

    preset_raw = os.getenv("PRESET_PATHS", "")
    preset_paths = (
        [p.strip() for p in preset_raw.split(";") if p.strip()]
        if preset_raw
        else PluginConfig().preset_paths
    )

    plugins = PluginConfig(
        vst2_paths=vst2_paths,
        vst3_path=os.getenv("VST3_PATH", PluginConfig.vst3_path),
        ableton_user_library=os.getenv("ABLETON_USER_LIBRARY", PluginConfig.ableton_user_library),
        db_path=os.getenv("PLUGIN_DB_PATH", PluginConfig.db_path),
        preset_paths=preset_paths,
    )

    return AppConfig(osc=osc, audio=audio, plugins=plugins)
