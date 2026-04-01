"""Plugin Intelligence MCP Server — catalog, presets, templates, recommendations.

Combines all plugin intelligence modules (scanner, catalog, presets, templates,
recommender) into a single MCP server accessible via stdio transport.
"""

from typing import Any

from mcp.server.fastmcp import FastMCP

from src.plugin_intelligence.catalog import PluginCatalog
from src.plugin_intelligence.kb_reader import KnowledgeBaseReader
from src.plugin_intelligence.presets import PresetManager
from src.plugin_intelligence.recommender import PluginRecommender
from src.plugin_intelligence.scanner import VSTScanner
from src.plugin_intelligence.templates import GenreTemplates
from src.shared.config import load_config
from src.shared.logger import get_logger

logger = get_logger(__name__)

# --- Server & modules init ---

mcp = FastMCP("Plugin Intelligence")

_config = load_config()
_scanner = VSTScanner(db_path=_config.plugins.db_path)
_catalog = PluginCatalog(db_path=_config.plugins.db_path)
_presets = PresetManager(db_path=_config.plugins.db_path)
_templates = GenreTemplates()
_kb = KnowledgeBaseReader()
_recommender = PluginRecommender(kb=_kb)


def _available_plugin_names() -> list[str]:
    """Get list of all plugin names from catalog for filtering."""
    return [p["name"] for p in _catalog.list_all_plugins()]


def _auto_init() -> None:
    """Auto-initialize DB on first run: scan plugins and presets if tables are empty."""
    try:
        plugins = _catalog.list_all_plugins()
        if not plugins:
            logger.info("Plugin catalog is empty — running auto-scan...")
            summary = _scanner.scan_all(
                vst2_paths=_config.plugins.vst2_paths,
                vst3_path=_config.plugins.vst3_path,
                user_library_path=_config.plugins.ableton_user_library,
            )
            cached = _scanner.get_cached_plugins()
            if cached:
                _catalog.import_from_scanner(cached)
            logger.info("Auto-scan complete: %s", summary)

        presets = _presets.list_presets()
        if not presets:
            all_preset_paths = (
                _config.plugins.preset_paths
                + _config.plugins.vst2_paths
                + [_config.plugins.vst3_path]
            )
            logger.info("Preset DB is empty — scanning %d paths...", len(all_preset_paths))
            found = _presets.scan_all_presets(all_preset_paths)
            logger.info("Preset scan complete: %d presets found", len(found))
    except Exception:
        logger.exception("Auto-init failed (non-fatal, tools still work)")


_auto_init()


# ──────────────────────── Scanner ────────────────────────


@mcp.tool()
async def scan_vst2(paths: list[str] | None = None) -> Any:
    """Scan directories for VST2 plugins (.dll). Uses config paths if none given."""
    scan_paths = paths or _config.plugins.vst2_paths
    return _scanner.scan_vst2(scan_paths)


@mcp.tool()
async def scan_vst3(path: str | None = None) -> Any:
    """Scan directory for VST3 plugins (.vst3 bundles)."""
    scan_path = path or _config.plugins.vst3_path
    return _scanner.scan_vst3(scan_path)


@mcp.tool()
async def scan_ableton_packs(user_library_path: str | None = None) -> Any:
    """Scan Ableton User Library for native presets and devices."""
    lib_path = user_library_path or _config.plugins.ableton_user_library
    return _scanner.scan_ableton_packs(lib_path)


@mcp.tool()
async def scan_all_plugins() -> Any:
    """Full scan of all VST2/VST3 dirs + Ableton User Library. Caches to SQLite."""
    summary = _scanner.scan_all(
        vst2_paths=_config.plugins.vst2_paths,
        vst3_path=_config.plugins.vst3_path,
        user_library_path=_config.plugins.ableton_user_library,
    )
    # Also import scanned plugins into catalog
    cached = _scanner.get_cached_plugins()
    if cached:
        _catalog.import_from_scanner(cached)
    return summary


@mcp.tool()
async def get_cached_plugins() -> Any:
    """Get all plugins from scanner cache (fast, no rescan)."""
    return _scanner.get_cached_plugins()


@mcp.tool()
async def get_cached_presets() -> Any:
    """Get all presets from scanner cache."""
    return _scanner.get_cached_presets()


# ──────────────────────── Catalog ────────────────────────


@mcp.tool()
async def list_all_plugins() -> Any:
    """List all plugins in the catalog (name, format, category, vendor)."""
    return _catalog.list_all_plugins()


@mcp.tool()
async def find_plugin(name: str) -> Any:
    """Search plugins by name (partial, case-insensitive)."""
    return _catalog.find_plugin(name)


@mcp.tool()
async def find_by_category(category: str) -> Any:
    """Find plugins by category (e.g. 'instrument', 'effect')."""
    return _catalog.find_by_category(category)


@mcp.tool()
async def find_by_subcategory(subcategory: str) -> Any:
    """Find plugins by subcategory (e.g. 'synth', 'eq', 'compressor', 'reverb')."""
    return _catalog.find_by_subcategory(subcategory)


@mcp.tool()
async def find_by_vendor(vendor: str) -> Any:
    """Find plugins by vendor name (e.g. 'FabFilter', 'Valhalla')."""
    return _catalog.find_by_vendor(vendor)


@mcp.tool()
async def find_instruments() -> Any:
    """List all instrument plugins (synths, samplers, keys)."""
    return _catalog.find_instrument()


@mcp.tool()
async def find_effects() -> Any:
    """List all effect plugins (EQ, compressor, reverb, delay, etc.)."""
    return _catalog.find_effect()


@mcp.tool()
async def get_plugin_info(plugin_id: int) -> Any:
    """Get detailed info about a plugin by its catalog ID."""
    result = _catalog.get_plugin_info(plugin_id)
    if result is None:
        return {"error": f"Plugin id={plugin_id} not found"}
    return result


@mcp.tool()
async def categorize_plugin(plugin_id: int, category: str, subcategory: str = "") -> Any:
    """Set category/subcategory for a plugin (e.g. 'effect', 'compressor')."""
    ok = _catalog.categorize_plugin(plugin_id, category, subcategory)
    if not ok:
        return {"error": f"Plugin id={plugin_id} not found"}
    return {"status": "updated", "id": plugin_id, "category": category, "subcategory": subcategory}


@mcp.tool()
async def set_plugin_vendor(plugin_id: int, vendor: str) -> Any:
    """Set vendor name for a plugin."""
    ok = _catalog.set_vendor(plugin_id, vendor)
    if not ok:
        return {"error": f"Plugin id={plugin_id} not found"}
    return {"status": "updated", "id": plugin_id, "vendor": vendor}


@mcp.tool()
async def plugin_stats() -> Any:
    """Get plugin count summary (total, instruments, effects, uncategorized)."""
    return _catalog.count()


# ──────────────────────── Presets ────────────────────────


@mcp.tool()
async def scan_presets(plugin_name: str, search_paths: list[str] | None = None) -> Any:
    """Scan directories for presets (.fxp, .fxb, .vstpreset, .adg) matching a plugin."""
    paths = search_paths or _config.plugins.vst2_paths + [_config.plugins.vst3_path]
    return _presets.scan_presets(plugin_name, paths)


@mcp.tool()
async def scan_all_presets(search_paths: list[str] | None = None) -> Any:
    """Scan all preset directories for every preset file."""
    paths = search_paths or _config.plugins.vst2_paths + [_config.plugins.vst3_path]
    return _presets.scan_all_presets(paths)


@mcp.tool()
async def find_preset(query: str) -> Any:
    """Search presets by name or plugin name."""
    return _presets.find_preset(query)


@mcp.tool()
async def list_presets(plugin_name: str | None = None) -> Any:
    """List presets, optionally filtered by plugin name."""
    return _presets.list_presets(plugin_name)


@mcp.tool()
async def create_adg_template(plugin_name: str, plugin_path: str, plugin_format: str = "vst2") -> Any:
    """Create a .adg file for loading a VST in Ableton (VST loading workaround)."""
    path = _presets.create_adg_template(plugin_name, plugin_path, plugin_format)
    return {"status": "created", "adg_path": path}


@mcp.tool()
async def list_adg_templates() -> Any:
    """List all generated .adg template files."""
    return _presets.list_adg_templates()


@mcp.tool()
async def preset_stats() -> Any:
    """Get preset count summary (total, scanned, generated)."""
    return _presets.count()


# ──────────────────────── Templates ────────────────────────


@mcp.tool()
async def get_mixing_template(
    track_type: str, genre: str | None = None, use_available: bool = True
) -> Any:
    """Get mixing chain template for a track type (vocal/drums/bass/guitar/synth/master).

    Args:
        track_type: Track type name.
        genre: Optional genre for genre-specific overrides (e.g. 'dark_rnb', 'trap').
        use_available: If True, filters by plugins in your catalog.
    """
    available = _available_plugin_names() if use_available else None
    return _templates.get_mixing_template(track_type, available, genre=genre)


@mcp.tool()
async def get_mastering_chain(target_lufs: float = -14.0, use_available: bool = True) -> Any:
    """Get mastering chain template. Default target: -14 LUFS (streaming standard)."""
    available = _available_plugin_names() if use_available else None
    return _templates.get_mastering_chain(target_lufs, available)


@mcp.tool()
async def get_genre_template(genre: str) -> Any:
    """Get genre session template (rnb_modern, pop, trap, lofi_hiphop)."""
    result = _templates.get_genre_template(genre)
    if result is None:
        return {"error": f"Unknown genre: {genre}", "available": _templates.list_genres()}
    return result


@mcp.tool()
async def get_full_session_plan(genre: str, use_available: bool = True) -> Any:
    """Get a complete session plan: genre template + mixing chains + master chain."""
    available = _available_plugin_names() if use_available else None
    result = _templates.get_full_session_plan(genre, available)
    if result is None:
        return {"error": f"Unknown genre: {genre}", "available": _templates.list_genres()}
    return result


@mcp.tool()
async def list_track_types() -> Any:
    """List available track types for mixing templates."""
    return _templates.list_track_types()


@mcp.tool()
async def list_genres() -> Any:
    """List available genre templates."""
    return _templates.list_genres()


# ──────────────────────── Recommender ────────────────────────


@mcp.tool()
async def suggest_chain(task: str, genre: str | None = None, use_available: bool = True) -> Any:
    """Suggest a plugin chain for a task (e.g. 'warm up vocals', 'add punch to drums').

    Args:
        task: Natural-language description of what you want to achieve.
        genre: Optional genre for KB-enriched recommendations (e.g. 'trap', 'dark_rnb').
        use_available: If True, marks which plugins you actually have.
    """
    available = _available_plugin_names() if use_available else None
    return _recommender.suggest_chain(task, available, genre=genre)


@mcp.tool()
async def suggest_fix(problem: str, track_type: str = "", use_available: bool = True) -> Any:
    """Suggest fixes for a mixing problem (e.g. 'too muddy', 'harsh vocals').

    Args:
        problem: Description of the issue.
        track_type: Optional track type for context (vocal, drums, bass, etc.).
        use_available: If True, marks which plugins you actually have.
    """
    available = _available_plugin_names() if use_available else None
    return _recommender.suggest_for_problem(problem, track_type, available)


@mcp.tool()
async def suggest_sidechain(use_available: bool = True) -> Any:
    """Get sidechain compression setup recommendations."""
    available = _available_plugin_names() if use_available else None
    return _recommender.suggest_sidechain(available)


# ──────────────────────── Knowledge Base ────────────────────────


@mcp.tool()
async def get_plugin_details(plugin_name: str) -> Any:
    """Get detailed plugin info from Knowledge Base.

    Returns sound character, key parameters, best use cases,
    genre-specific tricks, signal chain placement, and comparisons.
    Use this BEFORE suggesting plugins to understand their strengths.

    Args:
        plugin_name: Plugin name (supports fuzzy matching, e.g. 'Pro-Q 3').
    """
    info = _kb.get_plugin_info(plugin_name)
    if not info:
        return {"error": f"Plugin '{plugin_name}' not found in Knowledge Base"}
    return info


@mcp.tool()
async def suggest_chain_for_genre(
    task: str,
    genre: str,
    track_type: str = "vocal",
    use_available: bool = True,
) -> Any:
    """Suggest a mixing/processing chain with genre-specific settings.

    Combines recommender intelligence with Knowledge Base details.
    Returns chain with concrete parameter values tuned for the genre.

    Args:
        task: What you want to achieve (e.g. 'warm vocals', 'punchy drums').
        genre: Genre key (e.g. 'dark_rnb', 'trap', 'pop', 'drill', 'neo_soul').
        track_type: Track type for template (vocal, drums, bass, guitar, synth, master).
        use_available: If True, filters by plugins in your catalog.
    """
    available = _available_plugin_names() if use_available else None
    chain = _recommender.suggest_chain(task, available, genre=genre)
    template = _templates.get_mixing_template(track_type, available, genre=genre)
    return {"chain": chain, "template": template, "genre": genre, "track_type": track_type}


# ──────────────────────── Main ────────────────────────


if __name__ == "__main__":
    logger.info("Starting Plugin Intelligence MCP Server...")
    logger.info("Tools registered: %d", len(mcp._tool_manager._tools))
    mcp.run(transport="stdio")
