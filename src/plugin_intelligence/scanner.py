"""VST2/VST3 directory scanner (read-only) with SQLite cache."""

import os
import re
import sqlite3
import time
from pathlib import Path
from typing import Any

from src.shared.logger import get_logger

logger = get_logger(__name__)

# File extensions
VST2_EXTENSIONS = {".dll"}
VST3_EXTENSIONS = {".vst3"}
ABLETON_PRESET_EXTENSIONS = {".adg", ".adv", ".als", ".agr"}

# DLL names that are NOT VST plugins (runtime/system libraries).
# Matched against the file stem (no extension).
_NON_PLUGIN_DLL_PATTERNS = re.compile(
    r"^("
    # C++ / Qt / Boost / ICU runtime
    r"Qt5\w+|boost_\w+|icu\w+\d+|d3dcompiler\w*|tbb\w*|vcomp\d+"
    r"|harfbuzz\w*"
    # Graphics / media runtime
    r"|libEGL\w*|libGLESv2\w*|libcef\w*|libcrypto\w*|libssl\w*"
    r"|libsndfile\w*|libmp3lame\w*|libiomp5\w*|libmmd\w*|libzip\w*"
    r"|libcairo\w*|libglog\w*"
    # Adobe / Premiere / Lightroom
    r"|Adobe\w+|adobe_\w+|dva\w+|dynamiclink|Vulcan\w*"
    r"|CoolType|bridgetalk|substrate|CSXSManager|mona"
    r"|CRClient|agp\d+\w*|ahclient|Ag\w+|AXSLE|AXE\w+"
    r"|ASLFoundation|ACEWrapper|curculio"
    r"|LogSession|StoreProvider|archiving_toolkit"
    r"|cef_toolkit|coretech_toolkit|pdf_toolkit|xml_toolkit"
    r"|video_toolkit|ftp_client|net_client|catalog_converters"
    r"|Lightroom\w+|CameraRaw|image_analysis"
    # Media codecs
    r"|mc_\w+|CFH\w+|DNxHR|ProResOpt|QTParser|mp4decoder\w*"
    r"|avcodec\w*|avutil\w*|REDCuda\w*|REDDecoder\w*|REDOpenCL\w*"
    r"|REDR3D\w*|R2Clib\w*|kdu_\w+"
    # Host/engine internals (not user-facing plugins)
    r"|AudioFilterHost|AudioRenderer|AudioSupport"
    r"|EncoderHost|ExporterHost|ImporterHost|PluginSupport"
    r"|VideoFilterHost|VideoFrame|VideoRenderer"
    r"|MediaCore\w*|MediaFoundation|MediaUtils|PlatformAudio\w*"
    r"|DiscBurning|ProjectSupport|SweetPea\w*"
    r"|DynamicLinkMedia|Email|Headlights"
    r"|ImageRenderer|Memory|RuntimeInstaller"
    # Waves internals
    r"|WavesLib\d?\w*|wavessgapi|WavesReWire\w*|wf_sync"
    r"|WFCore|WFOz\w*|WFSQLite|WFWeb|WRServices"
    # iZotope internals (kernel DLLs, not the plugin wrappers)
    r"|iZ[A-Z]\w+"
    # Arturia internal processor engines
    r"|\w+Processor"
    r"|analoglab2Processor|PlugPlug|sfzengine\w*"
    # Controller / MIDI drivers
    r"|Mackie_Control|MiDiPLUS_Control|MIDI_Control|PhMIDI_Control"
    r"|MIDICommunication|SurfaceDriver\w*|MixerController\w*"
    r"|MixerCore|MixerSession\w*|BluetoothLE\w*"
    # Installer / system
    r"|NIInstall\w*|mEXE\w+|mFileBag\w+|mMSI\w+"
    r"|InnerProcessDictionary\w*|ISSkinU|PRM"
    r"|File Dialog\w*|monitor_module"
    # Misc runtime
    r"|onnxruntime|Microsoft\.\w+|DirectML"
    r"|opencv_\w+|mdengine|MLFoundation"
    r"|MeldaProductionAudioPluginKernel\w+"
    r"|MelodyneCore\w*"
    r"|Backend|ReWire"
    # Qt plugins (qgif, qjpeg, qwindows)
    r"|qgif|qjpeg|qwindows|windowsprintersupport"
    # Small helper DLLs
    r"|sqlite|socket|tag|ui|utest|iac|lua_sec"
    r"|BIB|BIBUtils|CIT|CITThreading|ARE|AGM|AIDE"
    r"|atl_audio|wichita\w*|xerces"
    r"|git2|JP2KLib|NkdPTP"
    # Synchro Arts internals
    r"|EMO-Track\w*|HotPlugins\w*|Overview\w*|SPRK\w*"
    r"|Meter Tap\w*"
    r"|CSynclavier\w*"
    # SoundToys EffectRack (huge host wrapper, not individual plugin)
    r"|EffectRack"
    # Waves internals (WavesLib with version numbers)
    r"|WavesLib\d[\w.]*"
    # RED video codecs
    r"|REDCuda[\w-]*|REDDecoder[\w-]*|REDOpenCL[\w-]*|REDR3D[\w-]*"
    # Misc missed patterns
    r"|CodecSupport|ColorSpaceConverter|Converter_\d[\w]*"
    r"|EDSDK|EdsImage"
    r"|File Dialog[\w -]*"
    r"|MatrixControlApp"
    r"|MelodyneCore[\w.-]*"
    r"|Meter Tap[\w ]*"
    r"|Microsoft\.[\w.]*"
    r"|Manipulator32"
    r"|Sonarworks_Reference4_x86"
    r"|Diva"  # x86; Diva(x64) is in VST3
    r"|Serum|SerumFX"  # x86; _x64 versions are the real ones
    r"|avcodec[\w-]*|avutil[\w-]*"
    r"|chrome_elf"
    r"|harfbuzz[\w-]*"
    r"|iZRX9[\w-]*"  # iZotope RX internal DLLs
    r"|libcairo[\w-]*|libcrypto[\w-]*|libsndfile[\w-]*|libssl[\w-]*"
    r"|mw32|mw64"
    r"|svml_dispmd"
    r"|TimeCarving"
    r"|ACE"  # generic helper DLL
    r"|PSP VintageMeter"
    r"|LibraryToolkit"
    r"|EMO[\w-]*TrackLib[\w_]*"
    r"|HotPluginsLib[\w_]*"
    r"|OverviewLib[\w_]*|OverviewSPRKLib[\w_]*"
    r"|SPRK[\w-]*TrackLib[\w_]*"
    r"|Omnisphere"  # dupes from E:\Music; VST3 version is authoritative
    r"|Keyscape"  # dupes from E:\Music
    r"|Trilian"  # dupes from E:\Music
    r"|WavesLib3[\w_.]*"
    r")$",
    re.IGNORECASE,
)


class VSTScanner:
    """Scans VST2/VST3 directories and Ableton User Library. Read-only.

    Results are cached in SQLite for fast subsequent access.
    Call close() when done to release the database file (important on Windows).
    """

    def __init__(self, db_path: str = "data/plugin_db.sqlite") -> None:
        self._db_path = db_path
        db_dir = os.path.dirname(self._db_path)
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)
        self._conn = sqlite3.connect(self._db_path)
        self._ensure_db()

    def close(self) -> None:
        """Close the SQLite connection and release the database file."""
        if self._conn:
            self._conn.close()
            self._conn = None  # type: ignore[assignment]

    def _ensure_db(self) -> None:
        """Create the cache table if it doesn't exist."""
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS scanned_plugins (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                path TEXT NOT NULL UNIQUE,
                format TEXT NOT NULL,
                size_mb REAL NOT NULL,
                modified_at TEXT,
                scanned_at REAL NOT NULL
            )
        """)
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS scanned_presets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                path TEXT NOT NULL UNIQUE,
                extension TEXT NOT NULL,
                parent_dir TEXT,
                size_mb REAL NOT NULL,
                scanned_at REAL NOT NULL
            )
        """)
        self._conn.commit()

    def scan_vst2(self, paths: list[str]) -> list[dict[str, Any]]:
        """Scan directories for VST2 plugins (.dll files).

        Args:
            paths: List of directory paths to scan.

        Returns:
            List of dicts: {name, path, format, size_mb, modified_at}.
        """
        results: list[dict[str, Any]] = []

        for dir_path in paths:
            p = Path(dir_path)
            if not p.exists() or not p.is_dir():
                logger.debug("VST2 path does not exist, skipping: %s", dir_path)
                continue

            for file_path in p.rglob("*.dll"):
                if not file_path.is_file():
                    continue
                stem = file_path.stem
                if _NON_PLUGIN_DLL_PATTERNS.match(stem):
                    continue
                try:
                    stat = file_path.stat()
                    results.append({
                        "name": stem,
                        "path": str(file_path),
                        "format": "vst2",
                        "size_mb": round(stat.st_size / (1024 * 1024), 2),
                        "modified_at": time.strftime(
                            "%Y-%m-%d %H:%M:%S", time.localtime(stat.st_mtime)
                        ),
                    })
                except OSError as e:
                    logger.warning("Cannot stat %s: %s", file_path, e)

        logger.info("Scanned VST2: %d plugins in %d paths", len(results), len(paths))
        return results

    def scan_vst3(self, path: str) -> list[dict[str, Any]]:
        """Scan directory for VST3 plugins (.vst3 bundles).

        VST3 plugins are typically folders with .vst3 extension.

        Args:
            path: Directory path to scan.

        Returns:
            List of dicts: {name, path, format, size_mb, modified_at}.
        """
        results: list[dict[str, Any]] = []
        p = Path(path)

        if not p.exists() or not p.is_dir():
            logger.debug("VST3 path does not exist, skipping: %s", path)
            return results

        for item in p.rglob("*.vst3"):
            if item.suffix.lower() in VST3_EXTENSIONS:
                try:
                    if item.is_dir():
                        # VST3 bundles are directories — sum contents
                        total_size = sum(
                            f.stat().st_size
                            for f in item.rglob("*")
                            if f.is_file()
                        )
                        mtime = item.stat().st_mtime
                    elif item.is_file():
                        total_size = item.stat().st_size
                        mtime = item.stat().st_mtime
                    else:
                        continue

                    results.append({
                        "name": item.stem,
                        "path": str(item),
                        "format": "vst3",
                        "size_mb": round(total_size / (1024 * 1024), 2),
                        "modified_at": time.strftime(
                            "%Y-%m-%d %H:%M:%S", time.localtime(mtime)
                        ),
                    })
                except OSError as e:
                    logger.warning("Cannot stat %s: %s", item, e)

        logger.info("Scanned VST3: %d plugins in %s", len(results), path)
        return results

    def scan_ableton_packs(
        self, user_library_path: str
    ) -> list[dict[str, Any]]:
        """Scan Ableton User Library for native presets and devices.

        Looks for .adg (racks), .adv (device presets), .agr (grooves),
        .als (live sets) files.

        Args:
            user_library_path: Path to Ableton User Library.

        Returns:
            List of dicts: {name, path, extension, parent_dir, size_mb}.
        """
        results: list[dict[str, Any]] = []
        p = Path(user_library_path)

        if not p.exists() or not p.is_dir():
            logger.debug("User Library does not exist: %s", user_library_path)
            return results

        for file_path in p.rglob("*"):
            if file_path.suffix.lower() in ABLETON_PRESET_EXTENSIONS and file_path.is_file():
                try:
                    stat = file_path.stat()
                    results.append({
                        "name": file_path.stem,
                        "path": str(file_path),
                        "extension": file_path.suffix.lower(),
                        "parent_dir": file_path.parent.name,
                        "size_mb": round(stat.st_size / (1024 * 1024), 2),
                    })
                except OSError as e:
                    logger.warning("Cannot stat %s: %s", file_path, e)

        logger.info(
            "Scanned Ableton User Library: %d presets in %s",
            len(results),
            user_library_path,
        )
        return results

    def scan_all(
        self,
        vst2_paths: list[str],
        vst3_path: str,
        user_library_path: str,
    ) -> dict[str, Any]:
        """Run full scan of all plugin directories and cache results.

        Args:
            vst2_paths: List of VST2 directories.
            vst3_path: VST3 directory.
            user_library_path: Ableton User Library path.

        Returns:
            Summary dict: {vst2_count, vst3_count, presets_count, total}.
        """
        vst2 = self.scan_vst2(vst2_paths)
        vst3 = self.scan_vst3(vst3_path)
        presets = self.scan_ableton_packs(user_library_path)

        self._cache_plugins(vst2 + vst3)
        self._cache_presets(presets)

        return {
            "vst2_count": len(vst2),
            "vst3_count": len(vst3),
            "presets_count": len(presets),
            "total": len(vst2) + len(vst3) + len(presets),
        }

    def get_cached_plugins(self) -> list[dict[str, Any]]:
        """Retrieve all cached plugins from SQLite."""
        self._conn.row_factory = sqlite3.Row
        rows = self._conn.execute(
            "SELECT name, path, format, size_mb, modified_at FROM scanned_plugins ORDER BY name"
        ).fetchall()
        self._conn.row_factory = None
        return [dict(row) for row in rows]

    def get_cached_presets(self) -> list[dict[str, Any]]:
        """Retrieve all cached presets from SQLite."""
        self._conn.row_factory = sqlite3.Row
        rows = self._conn.execute(
            "SELECT name, path, extension, parent_dir, size_mb FROM scanned_presets ORDER BY name"
        ).fetchall()
        self._conn.row_factory = None
        return [dict(row) for row in rows]

    def clear_cache(self) -> None:
        """Clear all cached scan results."""
        self._conn.execute("DELETE FROM scanned_plugins")
        self._conn.execute("DELETE FROM scanned_presets")
        self._conn.commit()
        logger.info("Plugin cache cleared")

    def _cache_plugins(self, plugins: list[dict[str, Any]]) -> None:
        """Write plugin scan results to SQLite cache."""
        now = time.time()
        self._conn.execute("DELETE FROM scanned_plugins")
        self._conn.executemany(
            """INSERT OR REPLACE INTO scanned_plugins
               (name, path, format, size_mb, modified_at, scanned_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            [
                (p["name"], p["path"], p["format"], p["size_mb"],
                 p.get("modified_at"), now)
                for p in plugins
            ],
        )
        self._conn.commit()
        logger.info("Cached %d plugins to SQLite", len(plugins))

    def _cache_presets(self, presets: list[dict[str, Any]]) -> None:
        """Write preset scan results to SQLite cache."""
        now = time.time()
        self._conn.execute("DELETE FROM scanned_presets")
        self._conn.executemany(
            """INSERT OR REPLACE INTO scanned_presets
               (name, path, extension, parent_dir, size_mb, scanned_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            [
                (p["name"], p["path"], p["extension"],
                 p.get("parent_dir"), p["size_mb"], now)
                for p in presets
            ],
        )
        self._conn.commit()
        logger.info("Cached %d presets to SQLite", len(presets))
