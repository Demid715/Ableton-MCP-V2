"""SQLite plugin catalog — CRUD operations with auto-categorization."""

import os
import sqlite3
from typing import Any

from src.shared.logger import get_logger

logger = get_logger(__name__)

# Known vendor mappings (plugin name substring → vendor)
VENDOR_MAP: dict[str, str] = {
    "fabfilter": "FabFilter",
    "pro-q": "FabFilter",
    "pro-r": "FabFilter",
    "pro-l": "FabFilter",
    "pro-c": "FabFilter",
    "pro-mb": "FabFilter",
    "pro-ds": "FabFilter",
    "saturn": "FabFilter",
    "timeless": "FabFilter",
    "volcano": "FabFilter",
    "simplon": "FabFilter",
    "serum": "Xfer Records",
    "omnisphere": "Spectrasonics",
    "keyscape": "Spectrasonics",
    "trilian": "Spectrasonics",
    "diva": "u-he",
    "vital": "Matt Tytel",
    "ana2": "Slate Digital",
    "ana 2": "Slate Digital",
    "valhalla": "Valhalla DSP",
    "izotope": "iZotope",
    "ozone": "iZotope",
    "nectar": "iZotope",
    "trash": "iZotope",
    "rx": "iZotope",
    "neutron": "iZotope",
    "soundtoys": "Soundtoys",
    "decapitator": "Soundtoys",
    "echoboy": "Soundtoys",
    "crystallizer": "Soundtoys",
    "little alterboy": "Soundtoys",
    "radiator": "Soundtoys",
    "softube": "Softube",
    "tsar": "Softube",
    "fet comp": "Softube",
    "tla-100a": "Softube",
    "ssl": "SSL",
    "eventide": "Eventide",
    "arturia": "Arturia",
    "waves": "Waves",
    "antares": "Antares",
    "auto-tune": "Antares",
    "celemony": "Celemony",
    "melodyne": "Celemony",
    "soothe": "oeksound",
    "kilohearts": "kiloHearts",
    "melda": "MeldaProduction",
    "plugin alliance": "Plugin Alliance",
    "slate": "Slate Digital",
    "pulsar": "Pulsar Audio",
    "xln": "XLN Audio",
    "xo": "XLN Audio",
    "rc-20": "XLN Audio",
    "cableguys": "Cableguys",
    "shaperbox": "Cableguys",
    "volumeshaper": "Cableguys",
    # Additional vendors
    "gullfoss": "Soundtheory",
    "manipulator": "Polyverse",
    "scaler": "Plugin Boutique",
    "sublab": "FAW",
    "trackspacer": "Wavesfactory",
    "portal": "Output",
    "movement": "Output",
    "thermal": "Output",
    "effectrix": "Sugar Bytes",
    "glitch2": "Illformed",
    "guitar rig": "Native Instruments",
    "labs": "Spitfire Audio",
    "sonarworks": "Sonarworks",
    "ds-10": "XLN Audio",
    "bias": "Positive Grid",
    "maag": "Maag Audio",
    "chandler": "Plugin Alliance",
    "vertigo": "Plugin Alliance",
    "camelcrusher": "Camel Audio",
    "camelphat": "Camel Audio",
    "camelspace": "Camel Audio",
    "alchemy": "Camel Audio",
    "halftime": "Cableguys",
    "curve2": "Cableguys",
    "filtershaper": "Cableguys",
    "midishaper": "Cableguys",
    "waveshapercm": "Cableguys",
    "pancake": "Cableguys",
    "faturator": "Softube",
    "spiff": "oeksound",
    "tranquilizr": "oeksound",
    "enforcer": "Boz Digital Labs",
    "phase plant": "kiloHearts",
    "snap heap": "kiloHearts",
    "multipass": "kiloHearts",
    "disperser": "kiloHearts",
    "slice eq": "kiloHearts",
    "carve eq": "kiloHearts",
    "khs ": "kiloHearts",
    "devilloc": "Soundtoys",
    "filterfreak": "Soundtoys",
    "littlemicroshift": "Soundtoys",
    "littleprimaltp": "Soundtoys",
    "panman": "Soundtoys",
    "phasemistress": "Soundtoys",
    "tremolator": "Soundtoys",
    "microshift": "Soundtoys",
    "psp ": "PSPaudioware",
    "stutter edit": "iZotope",
    "auto-key": "iZotope",
    "revoicepro": "Synchro Arts",
    "boom library": "Boom Library",
    "mathew lane": "Mathew Lane",
}

# Known category mappings (plugin name substring → (category, subcategory))
CATEGORY_MAP: dict[str, tuple[str, str]] = {
    # --- Synths ---
    "serum": ("instrument", "synth"),
    "omnisphere": ("instrument", "synth"),
    "diva": ("instrument", "synth"),
    "vital": ("instrument", "synth"),
    "ana2": ("instrument", "synth"),
    "ana 2": ("instrument", "synth"),
    "simplon": ("instrument", "synth"),
    "pigments": ("instrument", "synth"),
    "phase plant": ("instrument", "synth"),
    "curve2": ("instrument", "synth"),
    "sublab": ("instrument", "bass"),
    # Keys / Sampler
    "keyscape": ("instrument", "keys"),
    "trilian": ("instrument", "bass"),
    "labs": ("instrument", "sampler"),
    "scaler2": ("instrument", "utility"),
    "scaleraudio": ("instrument", "utility"),
    # --- EQ ---
    "pro-q": ("effect", "eq"),
    "gullfoss": ("effect", "eq"),
    "trackspacer": ("effect", "dynamic-eq"),
    "soothe": ("effect", "dynamic-eq"),
    "maag eq": ("effect", "eq"),
    "curve bender": ("effect", "eq"),
    "spliteq": ("effect", "eq"),
    "slice eq": ("effect", "eq"),
    "carve eq": ("effect", "eq"),
    "tranquilizr": ("effect", "eq"),
    "spiff": ("effect", "transient"),
    # --- Compressor ---
    "pro-c": ("effect", "compressor"),
    "pro-mb": ("effect", "compressor"),
    "fet comp": ("effect", "compressor"),
    "tla-100a": ("effect", "compressor"),
    "pulsar 1178": ("effect", "compressor"),
    # --- Limiter ---
    "pro-l": ("effect", "limiter"),
    "invisible_limiter": ("effect", "limiter"),
    # --- De-esser ---
    "pro-ds": ("effect", "de-esser"),
    # --- Reverb ---
    "pro-r": ("effect", "reverb"),
    "valhalla vintage": ("effect", "reverb"),
    "valhallavintage": ("effect", "reverb"),
    "tsar": ("effect", "reverb"),
    # --- Delay ---
    "valhalla delay": ("effect", "delay"),
    "valhalladelay": ("effect", "delay"),
    "echoboy": ("effect", "delay"),
    "timeless": ("effect", "delay"),
    # --- Saturation / Distortion ---
    "saturn": ("effect", "saturation"),
    "decapitator": ("effect", "saturation"),
    "trash": ("effect", "distortion"),
    "radiator": ("effect", "saturation"),
    "camelcrusher": ("effect", "distortion"),
    "camelphat": ("effect", "distortion"),
    "faturator": ("effect", "distortion"),
    "thermal": ("effect", "distortion"),
    # --- Modulation ---
    "volcano": ("effect", "filter"),
    "crystallizer": ("effect", "granular"),
    "little alterboy": ("effect", "pitch"),
    "camelspace": ("effect", "modulation"),
    # --- Vocal ---
    "auto-tune": ("effect", "pitch"),
    "melodyne": ("effect", "pitch"),
    "nectar": ("effect", "vocal-chain"),
    "manipulator": ("effect", "pitch"),
    # --- Mastering ---
    "ozone": ("effect", "mastering"),
    # --- Channel strip ---
    "neutron": ("effect", "channel-strip"),
    # --- Lo-fi / Creative ---
    "rc-20": ("effect", "lofi"),
    "halftime": ("effect", "creative"),
    "portal": ("effect", "granular"),
    "movement": ("effect", "creative"),
    "effectrix": ("effect", "creative"),
    "glitch2": ("effect", "creative"),
    "stutter edit": ("effect", "creative"),
    # --- Guitar ---
    "guitar rig": ("effect", "guitar-amp"),
    "bias_amp": ("effect", "guitar-amp"),
    "bias fx": ("effect", "guitar-amp"),
    # --- Drum machine ---
    "xo": ("instrument", "drums"),
    "ds-10": ("effect", "transient"),
    # --- Utility ---
    "auto-key": ("effect", "utility"),
    "sonarworks": ("effect", "utility"),
    "revoicepro": ("effect", "utility"),
    "waveshell": ("utility", "shell"),
    # --- Instrument (Camel Audio) ---
    "alchemy": ("instrument", "synth"),
    # --- Last stragglers ---
    "enforcer": ("effect", "transient"),
    "lfotool": ("effect", "modulation"),
    "stereo_imager": ("effect", "stereo"),
    "tico": ("effect", "utility"),
    "vc 2a": ("effect", "compressor"),
    "vertigo vsm": ("effect", "saturation"),
    "wave_shredder": ("effect", "distortion"),
}


class PluginCatalog:
    """SQLite-backed plugin catalog with CRUD and auto-categorization.

    Uses a separate 'plugins' table from the scanner's cache tables.
    Call close() when done to release the database file.
    """

    def __init__(self, db_path: str = "data/plugin_db.sqlite") -> None:
        self._db_path = db_path
        db_dir = os.path.dirname(self._db_path)
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)
        self._conn = sqlite3.connect(self._db_path)
        self._conn.row_factory = sqlite3.Row
        self._ensure_db()

    def close(self) -> None:
        """Close the SQLite connection."""
        if self._conn:
            self._conn.close()
            self._conn = None  # type: ignore[assignment]

    def _ensure_db(self) -> None:
        """Create the plugins table if it doesn't exist."""
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS plugins (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                path TEXT NOT NULL UNIQUE,
                format TEXT NOT NULL,
                category TEXT DEFAULT '',
                subcategory TEXT DEFAULT '',
                vendor TEXT DEFAULT '',
                size_mb REAL DEFAULT 0.0,
                modified_at TEXT DEFAULT ''
            )
        """)
        self._conn.commit()

    # --- CRUD ---

    def add_plugin(self, plugin: dict[str, Any]) -> int:
        """Add a plugin to the catalog. Auto-categorizes if fields are empty.

        Args:
            plugin: Dict with at least 'name', 'path', 'format'.
                    Optional: 'category', 'subcategory', 'vendor', 'size_mb', 'modified_at'.

        Returns:
            The row id of the inserted plugin.
        """
        name = plugin["name"]
        path = plugin["path"]
        fmt = plugin["format"]

        vendor = plugin.get("vendor", "") or _guess_vendor(name, path)
        category = plugin.get("category", "") or ""
        subcategory = plugin.get("subcategory", "") or ""

        if not category:
            cat, subcat = _guess_category(name, vendor)
            category = cat
            subcategory = subcategory or subcat

        cursor = self._conn.execute(
            """INSERT OR REPLACE INTO plugins
               (name, path, format, category, subcategory, vendor, size_mb, modified_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                name,
                path,
                fmt,
                category,
                subcategory,
                vendor,
                plugin.get("size_mb", 0.0),
                plugin.get("modified_at", ""),
            ),
        )
        self._conn.commit()
        logger.debug("Added plugin: %s (id=%d)", name, cursor.lastrowid)
        return cursor.lastrowid  # type: ignore[return-value]

    def add_plugins_batch(self, plugins: list[dict[str, Any]]) -> int:
        """Add multiple plugins in a single transaction.

        Args:
            plugins: List of plugin dicts (same format as add_plugin).

        Returns:
            Number of plugins added.
        """
        rows = []
        for p in plugins:
            name = p["name"]
            plugin_path = p.get("path", "")
            vendor = p.get("vendor", "") or _guess_vendor(name, plugin_path)
            category = p.get("category", "") or ""
            subcategory = p.get("subcategory", "") or ""
            if not category:
                cat, subcat = _guess_category(name, vendor)
                category = cat
                subcategory = subcategory or subcat

            rows.append((
                name,
                p["path"],
                p["format"],
                category,
                subcategory,
                vendor,
                p.get("size_mb", 0.0),
                p.get("modified_at", ""),
            ))

        self._conn.executemany(
            """INSERT OR REPLACE INTO plugins
               (name, path, format, category, subcategory, vendor, size_mb, modified_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            rows,
        )
        self._conn.commit()
        logger.info("Batch added %d plugins", len(rows))
        return len(rows)

    def get_plugin_info(self, plugin_id: int) -> dict[str, Any] | None:
        """Get full plugin info by ID.

        Returns:
            Plugin dict or None if not found.
        """
        row = self._conn.execute(
            "SELECT * FROM plugins WHERE id = ?", (plugin_id,)
        ).fetchone()
        return dict(row) if row else None

    def list_all_plugins(self) -> list[dict[str, Any]]:
        """List all plugins in the catalog, ordered by name."""
        rows = self._conn.execute(
            "SELECT * FROM plugins ORDER BY name"
        ).fetchall()
        return [dict(r) for r in rows]

    def find_plugin(self, name: str) -> list[dict[str, Any]]:
        """Search plugins by name (case-insensitive, partial match).

        Args:
            name: Search query (substring match).

        Returns:
            List of matching plugin dicts.
        """
        rows = self._conn.execute(
            "SELECT * FROM plugins WHERE LOWER(name) LIKE LOWER(?) ORDER BY name",
            (f"%{name}%",),
        ).fetchall()
        return [dict(r) for r in rows]

    def find_by_category(self, category: str) -> list[dict[str, Any]]:
        """Find plugins by category (exact match, case-insensitive).

        Args:
            category: Category string (e.g. 'instrument', 'effect').

        Returns:
            List of matching plugin dicts.
        """
        rows = self._conn.execute(
            "SELECT * FROM plugins WHERE LOWER(category) = LOWER(?) ORDER BY name",
            (category,),
        ).fetchall()
        return [dict(r) for r in rows]

    def find_by_subcategory(self, subcategory: str) -> list[dict[str, Any]]:
        """Find plugins by subcategory (exact match, case-insensitive).

        Args:
            subcategory: Subcategory string (e.g. 'synth', 'eq', 'compressor').

        Returns:
            List of matching plugin dicts.
        """
        rows = self._conn.execute(
            "SELECT * FROM plugins WHERE LOWER(subcategory) = LOWER(?) ORDER BY name",
            (subcategory,),
        ).fetchall()
        return [dict(r) for r in rows]

    def find_by_vendor(self, vendor: str) -> list[dict[str, Any]]:
        """Find plugins by vendor (case-insensitive, partial match).

        Args:
            vendor: Vendor name query.

        Returns:
            List of matching plugin dicts.
        """
        rows = self._conn.execute(
            "SELECT * FROM plugins WHERE LOWER(vendor) LIKE LOWER(?) ORDER BY name",
            (f"%{vendor}%",),
        ).fetchall()
        return [dict(r) for r in rows]

    def find_instrument(self) -> list[dict[str, Any]]:
        """Find all instrument plugins."""
        return self.find_by_category("instrument")

    def find_effect(self) -> list[dict[str, Any]]:
        """Find all effect plugins."""
        return self.find_by_category("effect")

    def categorize_plugin(
        self,
        plugin_id: int,
        category: str,
        subcategory: str = "",
    ) -> bool:
        """Manually set category/subcategory for a plugin.

        Args:
            plugin_id: Plugin row ID.
            category: New category.
            subcategory: New subcategory (optional).

        Returns:
            True if plugin was found and updated.
        """
        cursor = self._conn.execute(
            "UPDATE plugins SET category = ?, subcategory = ? WHERE id = ?",
            (category, subcategory, plugin_id),
        )
        self._conn.commit()
        if cursor.rowcount > 0:
            logger.debug("Categorized plugin id=%d → %s/%s", plugin_id, category, subcategory)
            return True
        return False

    def set_vendor(self, plugin_id: int, vendor: str) -> bool:
        """Manually set vendor for a plugin.

        Args:
            plugin_id: Plugin row ID.
            vendor: Vendor name.

        Returns:
            True if plugin was found and updated.
        """
        cursor = self._conn.execute(
            "UPDATE plugins SET vendor = ? WHERE id = ?",
            (vendor, plugin_id),
        )
        self._conn.commit()
        return cursor.rowcount > 0

    def delete_plugin(self, plugin_id: int) -> bool:
        """Delete a plugin from the catalog.

        Returns:
            True if plugin was found and deleted.
        """
        cursor = self._conn.execute(
            "DELETE FROM plugins WHERE id = ?", (plugin_id,)
        )
        self._conn.commit()
        return cursor.rowcount > 0

    def count(self) -> dict[str, int]:
        """Get plugin count summary.

        Returns:
            Dict with total, instruments, effects counts.
        """
        total = self._conn.execute("SELECT COUNT(*) FROM plugins").fetchone()[0]
        instruments = self._conn.execute(
            "SELECT COUNT(*) FROM plugins WHERE LOWER(category) = 'instrument'"
        ).fetchone()[0]
        effects = self._conn.execute(
            "SELECT COUNT(*) FROM plugins WHERE LOWER(category) = 'effect'"
        ).fetchone()[0]
        uncategorized = self._conn.execute(
            "SELECT COUNT(*) FROM plugins WHERE category = ''"
        ).fetchone()[0]
        return {
            "total": total,
            "instruments": instruments,
            "effects": effects,
            "uncategorized": uncategorized,
        }

    def import_from_scanner(
        self, plugins: list[dict[str, Any]]
    ) -> int:
        """Import plugins from VSTScanner results into the catalog.

        Auto-categorizes and auto-detects vendor.

        Args:
            plugins: List of dicts from VSTScanner (name, path, format, size_mb, modified_at).

        Returns:
            Number of plugins imported.
        """
        return self.add_plugins_batch(plugins)


# --- Auto-categorization helpers ---


# Path-based vendor detection: parent directory keyword → vendor
_PATH_VENDOR_MAP: dict[str, str] = {
    "arturia": "Arturia",
    "eventide": "Eventide",
    "fabfilter": "FabFilter",
    "izotope": "iZotope",
    "kilohearts": "kiloHearts",
    "melda": "MeldaProduction",
    "meldaproduction": "MeldaProduction",
    "native instruments": "Native Instruments",
    "psp": "PSPaudioware",
    "pspaudioware": "PSPaudioware",
    "plugin alliance": "Plugin Alliance",
    "slate digital": "Slate Digital",
    "softube": "Softube",
    "soundtoys": "Soundtoys",
    "spectrasonics": "Spectrasonics",
    "ssl": "SSL",
    "solid state logic": "SSL",
    "u-he": "u-he",
    "valhalla": "Valhalla DSP",
    "waves": "Waves",
    "xfer": "Xfer Records",
    "xln": "XLN Audio",
    "cableguys": "Cableguys",
    "camel": "Camel Audio",
    "antares": "Antares",
    "celemony": "Celemony",
    "oeksound": "oeksound",
    "pulsar": "Pulsar Audio",
    "output": "Output",
    "sugar bytes": "Sugar Bytes",
    "illformed": "Illformed",
    "polyverse": "Polyverse",
    "sonarworks": "Sonarworks",
    "positive grid": "Positive Grid",
    "spitfire": "Spitfire Audio",
    "synchro arts": "Synchro Arts",
    "boom library": "Boom Library",
    "wavesfactory": "Wavesfactory",
    "boz digital": "Boz Digital Labs",
    "maag": "Maag Audio",
    "mathew lane": "Mathew Lane",
    "a.o.m": "A.O.M",
    "soundtheory": "Soundtheory",
    "plugin boutique": "Plugin Boutique",
    "faw": "FAW",
}


def _guess_vendor(name: str, path: str = "") -> str:
    """Guess vendor from plugin name and path using known mappings."""
    name_lower = name.lower()
    for key, vendor in VENDOR_MAP.items():
        if key in name_lower:
            return vendor

    # Try path-based detection (parent directory, full path)
    if path:
        path_lower = path.lower().replace("\\", "/")
        for key, vendor in _PATH_VENDOR_MAP.items():
            if key in path_lower:
                return vendor

    return ""


def _guess_category(name: str, vendor: str = "") -> tuple[str, str]:
    """Guess (category, subcategory) from plugin name and vendor.

    Uses three tiers:
    1. Specific CATEGORY_MAP entries (highest priority)
    2. Vendor-specific categorization rules
    3. Generic keyword fallback
    """
    name_lower = name.lower()

    # Tier 1: Specific known plugins
    for key, (cat, subcat) in CATEGORY_MAP.items():
        if key in name_lower:
            return cat, subcat

    # Tier 2: Vendor-specific rules
    vendor_lower = vendor.lower() if vendor else ""

    if vendor_lower == "arturia":
        return _categorize_arturia(name_lower)
    if vendor_lower == "meldaproduction":
        return _categorize_melda(name_lower)
    if vendor_lower == "pspaudioware":
        return _categorize_psp(name_lower)
    if vendor_lower == "kilohearts":
        return _categorize_kilohearts(name_lower)
    if vendor_lower == "eventide":
        return _categorize_eventide(name_lower)
    if vendor_lower == "soundtoys":
        return _categorize_soundtoys(name_lower)
    if vendor_lower == "cableguys":
        return _categorize_cableguys(name_lower)
    if vendor_lower == "izotope":
        return _categorize_izotope(name_lower)
    if vendor_lower == "ssl":
        return _categorize_ssl(name_lower)
    if vendor_lower == "waves":
        return "effect", "multi-fx"
    if vendor_lower == "camel audio":
        return "effect", "creative"
    if vendor_lower == "boom library":
        return "instrument", "sfx"
    if vendor_lower == "a.o.m":
        return _categorize_aom(name_lower)

    # Tier 3: Generic keyword fallback
    return _categorize_by_keywords(name_lower)


# --- Vendor-specific categorizers ---


def _categorize_arturia(name: str) -> tuple[str, str]:
    """Arturia: mostly instrument/synth, some keys, VC 2A is compressor."""
    if "vc 2a" in name:
        return "effect", "compressor"
    if any(k in name for k in ["piano", "stage-73", "wurli", "clavinet",
                                "farfisa", "vox continental", "b-3",
                                "solina", "mellotron"]):
        return "instrument", "keys"
    if "vocoder" in name:
        return "effect", "vocoder"
    return "instrument", "synth"


def _categorize_melda(name: str) -> tuple[str, str]:
    """MeldaProduction: categorize M* plugins by name keywords."""
    # Instruments
    if any(k in name for k in ["mpowersynth", "mdrummer", "moscillator",
                                "msoundfactory"]):
        return "instrument", "synth"
    # EQ
    if any(k in name for k in ["equalizer", "equalizerlp", "freeformeq",
                                "freeformanalog", "dynamiceq", "autoequalizer",
                                "autoequalizer", "turboEq", "turboeq"]):
        return "effect", "eq"
    # Compressor
    if any(k in name for k in ["mcompressor", "mmoderncompressor",
                                "mturbocomp"]):
        return "effect", "compressor"
    # Limiter
    if any(k in name for k in ["mlimiter", "multramaxim", "maximizer"]):
        return "effect", "limiter"
    # Dynamics
    if any(k in name for k in ["mdynamics", "mratio"]):
        return "effect", "dynamics"
    # Reverb
    if any(k in name for k in ["mreverb", "mconvolution", "mcharmverb",
                                "mturboreverb"]):
        return "effect", "reverb"
    # Delay
    if any(k in name for k in ["mdelay", "mspectraldelay", "mturbodelay"]):
        return "effect", "delay"
    # Saturation
    if any(k in name for k in ["msaturator", "mpolysaturator"]):
        return "effect", "saturation"
    # Distortion
    if "mdistortion" in name:
        return "effect", "distortion"
    # Filter
    if any(k in name for k in ["mfilter", "mbandpass"]):
        return "effect", "filter"
    # Modulation
    if any(k in name for k in ["mflanger", "mphaser", "mvibrato", "mtremolo",
                                "mautopan", "mvintagerotary", "mrotary",
                                "mchorus"]):
        return "effect", "modulation"
    # Pitch
    if any(k in name for k in ["mautopitch", "mharmonizer", "munison"]):
        return "effect", "pitch"
    # Stereo
    if any(k in name for k in ["mstereo", "mimager"]):
        return "effect", "stereo"
    # Analysis / Metering
    if any(k in name for k in ["manalyzer", "mmultianalyzer",
                                "mloudnessanalyzer", "moscilloscope",
                                "mtuner", "mstereoscope", "mcompare"]):
        return "effect", "analysis"
    # Transient
    if "mtransient" in name:
        return "effect", "transient"
    # Guitar
    if any(k in name for k in ["mturboamp", "mcabinet", "mguitararchitect"]):
        return "effect", "guitar-amp"
    # Drums
    if any(k in name for k in ["mdrumenhancer", "mdrumlevel", "mdrumreplacer"]):
        return "effect", "drums"
    # Vocoder
    if "mvocoder" in name:
        return "effect", "vocoder"
    # Creative / Multi-FX
    if any(k in name for k in ["mbitfun", "mcomb", "mfreqshifter",
                                "mgranular", "mrhythmizer", "mringmod",
                                "mtransformer", "mwavefolder", "mwaveshaper",
                                "mwobbler", "msuperlooper", "mmorph",
                                "mcharacter", "mbassador", "mphatik",
                                "mspectral"]):
        return "effect", "creative"
    # Utility
    if any(k in name for k in ["mautovolume", "mautostereofix", "mautoalign",
                                "mchannelmatrix", "mnotepad", "mutility",
                                "mrecorder", "mmetronome", "mccgenerator",
                                "mnoisegenerator", "mfreeformphase"]):
        return "effect", "utility"
    # MXXX = multi-fx
    if "mxxx" in name:
        return "effect", "multi-fx"
    # Default for Melda
    return "effect", ""


def _categorize_psp(name: str) -> tuple[str, str]:
    """PSPaudioware: categorize PSP plugins by name keywords."""
    # EQ
    if any(k in name for k in ["classicq", "consoleq", "masterq", "nobleq",
                                "retroq", "preqursor", " e27", "mcq"]):
        return "effect", "eq"
    # Compressor
    if any(k in name for k in ["busspressor", "fetpressor", "mastercomp",
                                "microcomp", "oldtimer", "mixpressor",
                                "xenon"]):
        return "effect", "compressor"
    # Reverb
    if any(k in name for k in ["2445", "easyverb", "pianoverb", "springbox"]):
        return "effect", "reverb"
    # Delay
    if any(k in name for k in ["608", " 84", " 85", "echo", "psp42",
                                "stompdelay"]):
        return "effect", "delay"
    # Saturation / Warmth
    if any(k in name for k in ["saturator", "vintagewarmer", "microwarmer",
                                "n2o", "neon", "mixsaturator"]):
        return "effect", "saturation"
    # Filter
    if "stompfilter" in name:
        return "effect", "filter"
    # Gate
    if "mixgate" in name:
        return "effect", "gate"
    # Stereo
    if any(k in name for k in ["pseudostereo", "stereoanalyser",
                                "stereocontroller", "stereoenhancer"]):
        return "effect", "stereo"
    # Metering
    if any(k in name for k in ["ppm", "triplemeter", "vu2"]):
        return "effect", "metering"
    # Modulation
    if any(k in name for k in ["lotary", "b-scanner"]):
        return "effect", "modulation"
    # Utility
    if any(k in name for k in ["mixbass", "mixtreble", "mixsync",
                                "x-dither", "dither"]):
        return "effect", "utility"
    return "effect", ""


def _categorize_kilohearts(name: str) -> tuple[str, str]:
    """kiloHearts: categorize kHs plugins and Phase Plant/Snap Heap/Multipass."""
    # Instruments
    if any(k in name for k in ["khs one", "phase plant"]):
        return "instrument", "synth"
    # Multi-FX hosts
    if any(k in name for k in ["snap heap", "multipass"]):
        return "effect", "multi-fx"
    # EQ
    if "3-band eq" in name or "eq" in name:
        return "effect", "eq"
    # Compressor / Dynamics
    if any(k in name for k in ["compressor", "dynamics"]):
        return "effect", "compressor"
    if "limiter" in name:
        return "effect", "limiter"
    if "gate" in name:
        return "effect", "gate"
    # Reverb
    if any(k in name for k in ["reverb", "convolver"]):
        return "effect", "reverb"
    # Delay
    if any(k in name for k in ["delay", "reverser"]):
        return "effect", "delay"
    # Distortion
    if any(k in name for k in ["bitcrush", "distortion", "disperser"]):
        return "effect", "distortion"
    # Modulation
    if any(k in name for k in ["chorus", "ensemble", "flanger", "phaser",
                                "trance gate"]):
        return "effect", "modulation"
    # Filter
    if "filter" in name:
        return "effect", "filter"
    # Pitch
    if any(k in name for k in ["pitch shifter", "frequency shifter"]):
        return "effect", "pitch"
    # Transient
    if "transient" in name:
        return "effect", "transient"
    # Utility
    if any(k in name for k in ["gain", "haas", "stereo", "tape stop",
                                "ring mod", "resonator"]):
        return "effect", "utility"
    return "effect", ""


def _categorize_eventide(name: str) -> tuple[str, str]:
    """Eventide: reverbs, delays, pitch, modulation, creative effects."""
    # Reverb
    if any(k in name for k in ["room", "verb", "blackhole", "sp2016",
                                "spring"]):
        return "effect", "reverb"
    # Delay
    if any(k in name for k in ["delay", "ultratap"]):
        return "effect", "delay"
    # Pitch / Harmonizer
    if any(k in name for k in ["h910", "h949", "micropitch", "octavox",
                                "quadravox"]):
        return "effect", "pitch"
    # EQ
    if "spliteq" in name:
        return "effect", "eq"
    # Compressor
    if "omnipressor" in name:
        return "effect", "compressor"
    # Distortion
    if any(k in name for k in ["crushstation", "crystals"]):
        return "effect", "distortion"
    # Modulation
    if any(k in name for k in ["flanger", "phaser", "rotary", "tricerachorus",
                                "undulator"]):
        return "effect", "modulation"
    # Stereo
    if "microshift" in name:
        return "effect", "stereo"
    # Channel strip
    if "ultrachannel" in name:
        return "effect", "channel-strip"
    # Multi-FX
    if any(k in name for k in ["physion", "h3000"]):
        return "effect", "multi-fx"
    # Utility
    if any(k in name for k in ["precision time", "eq45", "eq65"]):
        return "effect", "utility"
    return "effect", ""


def _categorize_soundtoys(name: str) -> tuple[str, str]:
    """Soundtoys: saturation, delay, modulation, filter, creative."""
    if any(k in name for k in ["devilloc", "decapitator", "radiator"]):
        return "effect", "saturation"
    if any(k in name for k in ["echoboy", "primaltap", "littleprimaltap"]):
        return "effect", "delay"
    if any(k in name for k in ["filterfreak"]):
        return "effect", "filter"
    if any(k in name for k in ["crystallizer"]):
        return "effect", "granular"
    if any(k in name for k in ["little alterboy", "littlealterboy"]):
        return "effect", "pitch"
    if any(k in name for k in ["littlemicroshift", "microshift"]):
        return "effect", "stereo"
    if any(k in name for k in ["tremolator", "panman", "phasemistress"]):
        return "effect", "modulation"
    return "effect", "creative"


def _categorize_cableguys(name: str) -> tuple[str, str]:
    """Cableguys: creative modulation tools."""
    if any(k in name for k in ["volumeshaper"]):
        return "effect", "dynamics"
    if any(k in name for k in ["shaperbox"]):
        return "effect", "multi-fx"
    if any(k in name for k in ["filtershaper"]):
        return "effect", "filter"
    if any(k in name for k in ["waveshaper", "wave_shredder"]):
        return "effect", "distortion"
    if "midishaper" in name:
        return "effect", "midi"
    if "pancake" in name:
        return "effect", "modulation"
    if "halftime" in name:
        return "effect", "creative"
    if "curve2" in name:
        return "instrument", "synth"
    return "effect", "creative"


def _categorize_izotope(name: str) -> tuple[str, str]:
    """iZotope: mastering, mixing, restoration, creative."""
    if "ozone" in name:
        return "effect", "mastering"
    if "neutron" in name:
        return "effect", "channel-strip"
    if "nectar" in name:
        return "effect", "vocal-chain"
    if "trash" in name:
        return "effect", "distortion"
    if "rx" in name:
        return "effect", "restoration"
    if "auto-key" in name:
        return "effect", "utility"
    if "stutter edit" in name:
        return "effect", "creative"
    return "effect", ""


def _categorize_ssl(name: str) -> tuple[str, str]:
    """SSL: channel strips and EQs."""
    if any(k in name for k in ["eq45", "eq65"]):
        return "effect", "eq"
    if "echannel" in name:
        return "effect", "channel-strip"
    return "effect", "channel-strip"


def _categorize_aom(name: str) -> tuple[str, str]:
    """A.O.M: limiters and stereo tools."""
    if "limiter" in name:
        return "effect", "limiter"
    if "stereo" in name or "imager" in name:
        return "effect", "stereo"
    return "effect", ""


def _categorize_by_keywords(name: str) -> tuple[str, str]:
    """Generic keyword-based fallback for uncategorized plugins."""
    # EQ
    if any(k in name for k in [" eq", "equalizer"]):
        return "effect", "eq"
    # Compressor
    if any(k in name for k in ["compressor", "comp "]):
        return "effect", "compressor"
    # Limiter
    if "limiter" in name:
        return "effect", "limiter"
    # Reverb
    if "reverb" in name or "verb" in name:
        return "effect", "reverb"
    # Delay
    if "delay" in name:
        return "effect", "delay"
    # Distortion
    if "distortion" in name:
        return "effect", "distortion"
    # Filter
    if "filter" in name:
        return "effect", "filter"
    # Pitch
    if "pitch" in name:
        return "effect", "pitch"
    # Synth
    if "synth" in name:
        return "instrument", "synth"
    # Dither
    if "dither" in name:
        return "effect", "utility"
    # Panner
    if "panner" in name or "pan " in name:
        return "effect", "utility"
    return "", ""
