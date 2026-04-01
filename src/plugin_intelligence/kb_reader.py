"""Knowledge Base reader — parses plugin reference markdown files.

Reads all *-detailed.md files from the KB plugin reference folder,
extracts structured plugin data, and provides search/query API.
Lazy-loads and caches all data on first access.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from src.shared.logger import get_logger

logger = get_logger(__name__)

# Default KB path relative to project root
_DEFAULT_KB_REL = Path("knowledge/07-plugin-reference")


def _normalize_name(name: str) -> str:
    """Normalize a plugin name for matching: lowercase, strip vendor prefix, collapse spaces."""
    name = name.lower().strip()
    # Remove common vendor prefixes for fuzzy matching
    for prefix in ("fabfilter ", "soundtoys ", "izotope ", "valhalla ", "waves ", "softube ",
                   "eventide ", "meldaproduction ", "melda ", "psp ", "kilohearts ", "khs ",
                   "cableguys ", "xln audio ", "antares ", "arturia ", "oeksound "):
        if name.startswith(prefix):
            name = name[len(prefix):]
            break
    # Collapse whitespace, remove hyphens for matching (Pro-Q 3 == ProQ3)
    name = re.sub(r"[\s\-]+", "", name)
    return name


def _extract_category_from_filename(filename: str) -> str:
    """Extract category name from filename like 'compressors-limiters-detailed.md'."""
    return filename.replace("-detailed.md", "").replace("-", "_")


class KnowledgeBaseReader:
    """Reads and caches plugin info from Knowledge Base markdown files.

    Usage:
        kb = KnowledgeBaseReader()
        info = kb.get_plugin_info("FabFilter Pro-C 2")
        plugins = kb.search_plugins_for_role("compressor")
    """

    def __init__(self, kb_path: Path | str | None = None) -> None:
        if kb_path is not None:
            self._kb_path = Path(kb_path)
        else:
            # Walk up from this file to find project root (ableton-mcp/src/plugin_intelligence/)
            # KB is at project parent level: ../knowledge/07-plugin-reference/
            project_root = Path(__file__).resolve().parents[2]  # ableton-mcp/
            self._kb_path = project_root.parent / _DEFAULT_KB_REL
        self._cache: dict[str, dict[str, Any]] = {}
        self._norm_index: dict[str, str] = {}  # normalized_name -> original_key
        self._categories: list[str] = []
        self._loaded = False

    def _ensure_loaded(self) -> None:
        """Lazy-load all KB files on first access."""
        if self._loaded:
            return
        self._load_all()
        self._loaded = True

    def _load_all(self) -> None:
        """Parse all *-detailed.md files."""
        if not self._kb_path.exists():
            logger.warning("KB path does not exist: %s", self._kb_path)
            return

        md_files = sorted(self._kb_path.glob("*-detailed.md"))
        logger.info("Loading %d KB files from %s", len(md_files), self._kb_path)

        for md_file in md_files:
            category = _extract_category_from_filename(md_file.name)
            if category not in self._categories:
                self._categories.append(category)
            try:
                text = md_file.read_text(encoding="utf-8")
                self._parse_file(text, category)
            except Exception:
                logger.exception("Failed to parse KB file: %s", md_file.name)

        logger.info("Loaded %d plugins from KB", len(self._cache))

    def _parse_file(self, text: str, category: str) -> None:
        """Parse a single KB markdown file into plugin entries."""
        # Skip YAML frontmatter
        if text.startswith("---"):
            end = text.find("---", 3)
            if end != -1:
                text = text[end + 3:]

        # Try numbered headers first: ## N. or ### N. Plugin Name
        # Supports: "### 5.", "### 5b.", "### 5c.", "### 1-4.", "### 10-13."
        sections = re.split(r"\n#{2,3}\s+\d+(?:[a-c]|-\d+)?\.\s+", text)
        if len(sections) > 1:
            for section in sections[1:]:
                # Handle "Name & N. Name2" or "Name, N. Name2" — split into entries
                parts = re.split(r"(?:\s+&\s+|\s*,\s+)\d+(?:[a-c]|-\d+)?\.\s+", section)
                for part in parts:
                    part = part.strip()
                    if part:
                        self._parse_plugin_section(part, category)
            return

        # Try bold-numbered format: **N. Plugin Name (Vendor)**
        sections = re.split(r"\n\*\*\d+(?:[a-c]|-\d+)?\.\s+", text)
        if len(sections) > 1:
            for section in sections[1:]:
                # Strip trailing ** from plugin name line
                lines = section.strip().split("\n")
                if lines:
                    lines[0] = lines[0].rstrip("*").strip()
                self._parse_plugin_section("\n".join(lines), category)
            return

        # Try unnumbered headers: ### Name or #### Name (Vendor)
        # Used by mastering-ozone and stereo-vocal-channel files
        sections = re.split(r"\n#{3,4}\s+(?!(?:I{1,3}V?|V?I{0,3})\.\s)", text)
        if len(sections) > 1:
            for section in sections[1:]:
                # Only parse sections with plugin-like content, skip group headers
                if any(kw in section for kw in ("Sound Character", "Best Use", "Характер звука",
                                                 "Лучшее для", "Genre Trick", "Механизм")):
                    self._parse_plugin_section(section, category)

    def _parse_plugin_section(self, section: str, category: str) -> None:
        """Parse a single plugin section."""
        lines = section.strip().split("\n")
        if not lines:
            return

        # First line is the plugin name (possibly with extra info in parens)
        name_line = lines[0].strip()
        # Remove trailing markdown formatting
        name_line = re.sub(r"\s*#+\s*$", "", name_line)
        # Extract name — take everything, including parenthetical vendor info
        plugin_name = name_line.strip()
        if not plugin_name:
            return

        data: dict[str, Any] = {
            "name": plugin_name,
            "category": category,
            "sound_character": "",
            "best_use": "",
            "key_params": "",
            "key_advantages": [],
            "weaknesses": "",
            "cpu": "",
            "genres": "",
            "comparison": "",
            "genre_tricks": {},
            "signal_chain": "",
            "description": "",
            "uniqueness": "",
        }

        body = "\n".join(lines[1:])
        self._extract_fields(body, data)

        # Store with original name as key
        key = plugin_name.lower()
        self._cache[key] = data
        # Build normalized index for fuzzy matching
        norm = _normalize_name(plugin_name)
        self._norm_index[norm] = key

    def _extract_fields(self, body: str, data: dict[str, Any]) -> None:
        """Extract structured fields from plugin section body."""
        # Pattern 1 fields (earlier KB files)
        self._extract_single(body, r"\*\*Звуковой характер:\*\*\s*(.+?)(?:\n\n|\n\*\*|\Z)", data, "sound_character")
        self._extract_single(body, r"\*\*Характер звука:\*\*\s*(.+?)(?:\n\n|\n\*\*|\Z)", data, "sound_character")
        self._extract_single(body, r"\*\*Лучше всего для:\*\*\s*(.+?)(?:\n\n|\n\*\*|\Z)", data, "best_use")
        self._extract_single(body, r"\*\*Лучшее применение:\*\*\s*(.+?)(?:\n\n|\n\*\*|\Z)", data, "best_use")
        self._extract_single(body, r"\*\*Что делает:\*\*\s*(.+?)(?:\n\n|\n-\s*\*\*|\Z)", data, "description")
        self._extract_single(body, r"\*\*Что это:\*\*\s*(.+?)(?:\n\n|\n-\s*\*\*|\Z)", data, "description")
        self._extract_single(body, r"\*\*Ключевые параметры:\*\*\s*(.+?)(?:\n\n|\n-\s*\*\*|\Z)", data, "key_params")
        self._extract_single(body, r"\*\*Слабые стороны:\*\*\s*(.+?)(?:\n\n|\n\*\*|\Z)", data, "weaknesses")
        self._extract_single(body, r"\*\*CPU:\*\*\s*(.+?)(?:\n\n|\n\*\*|\Z)", data, "cpu")
        self._extract_single(body, r"\*\*Жанры:\*\*\s*(.+?)(?:\n\n|\n\*\*|\Z)", data, "genres")
        self._extract_single(body, r"\*\*Сравнение:\*\*\s*(.+?)(?:\n\n|\n\*\*|\Z)", data, "comparison")
        self._extract_single(body, r"\*\*Signal Chain:\*\*\s*(.+?)(?:\n\n|\n-\s*\*\*|\Z)", data, "signal_chain")
        self._extract_single(body, r"\*\*Цепочка:\*\*\s*(.+?)(?:\n\n|\n\*\*|\Z)", data, "signal_chain")
        self._extract_single(body, r"\*\*Уникальность:\*\*\s*(.+?)(?:\n\n|\n-\s*\*\*|\Z)", data, "uniqueness")
        self._extract_single(body, r"\*\*Когда выбирать:\*\*\s*(.+?)(?:\n\n|\n-\s*\*\*|\Z)", data, "comparison")

        # vs alternatives (comparison in pattern 2)
        vs_match = re.search(r"\*\*vs\s+(.+?):\*\*\s*(.+?)(?:\n\n|\n-\s*\*\*|\Z)", body, re.DOTALL)
        if vs_match and not data["comparison"]:
            data["comparison"] = f"vs {vs_match.group(1).strip()}: {vs_match.group(2).strip()}"

        # Key advantages (bullet list)
        adv_block = re.search(
            r"\*\*Ключевые преимущества:\*\*\s*\n((?:\s*-\s+.+\n?)+)",
            body,
        )
        if adv_block:
            items = re.findall(r"-\s+(.+)", adv_block.group(1))
            data["key_advantages"] = [i.strip() for i in items]

        # Key features (bullet list, alternative label)
        feat_block = re.search(
            r"\*\*Ключевые особенности:\*\*\s*\n((?:\s*-\s+.+\n?)+)",
            body,
        )
        if feat_block and not data["key_advantages"]:
            items = re.findall(r"-\s+(.+)", feat_block.group(1))
            data["key_advantages"] = [i.strip() for i in items]

        # Genre tricks
        self._extract_genre_tricks(body, data)

    def _extract_single(
        self, body: str, pattern: str, data: dict[str, Any], field: str
    ) -> None:
        """Extract a single-value field if not already set."""
        if data.get(field):
            return
        m = re.search(pattern, body, re.DOTALL)
        if m:
            val = m.group(1).strip()
            # Clean up multiline values
            val = re.sub(r"\n\s*", " ", val)
            data[field] = val

    def _extract_genre_tricks(self, body: str, data: dict[str, Any]) -> None:
        """Extract genre-specific tricks from KB section."""
        tricks: dict[str, str] = {}

        # Pattern: **Genre Tricks:** followed by genre sub-items
        # Or direct genre labels: **R&B:** ... **Trap:** ...
        genre_labels = [
            ("R&B", "rnb"), ("Trap", "trap"), ("Pop", "pop"),
            ("Drill", "drill"), ("Neo-Soul", "neo_soul"), ("House", "house"),
            ("Afrobeats", "afrobeats"), ("Reggaeton", "reggaeton"),
            ("Lo-fi", "lofi"), ("EDM", "edm"), ("Rock", "rock"),
        ]
        for label, key in genre_labels:
            pattern = rf"\*\*{re.escape(label)}:\*\*\s*(.+?)(?:\n\s*-\s*\*\*|\n\n|\Z)"
            m = re.search(pattern, body, re.DOTALL)
            if m:
                val = m.group(1).strip()
                val = re.sub(r"\n\s*", " ", val)
                tricks[key] = val

        # Also match "Рекомендуемые настройки (Genre):" pattern
        settings_matches = re.finditer(
            r"\*\*Рекомендуемые настройки\s*\(([^)]+)\):\*\*\s*(.+?)(?:\n\n|\n\*\*|\Z)",
            body,
            re.DOTALL,
        )
        for m in settings_matches:
            genre_raw = m.group(1).strip().lower()
            val = m.group(2).strip()
            val = re.sub(r"\n\s*", " ", val)
            # Map common names to keys
            for label, key in genre_labels:
                if label.lower() in genre_raw:
                    tricks[key] = val
                    break
            else:
                tricks[genre_raw] = val

        if tricks:
            data["genre_tricks"] = tricks

    # --- Public API ---

    def get_plugin_info(self, plugin_name: str) -> dict[str, Any] | None:
        """Get detailed plugin info from KB.

        Supports fuzzy matching: 'Pro-Q 3' matches 'FabFilter Pro-Q 3'.

        Returns:
            Dict with name, sound_character, best_use, key_params, genre_tricks, etc.
            None if not found.
        """
        self._ensure_loaded()

        # Exact key match
        key = plugin_name.lower()
        if key in self._cache:
            return self._cache[key]

        # Normalized fuzzy match
        norm = _normalize_name(plugin_name)
        if norm in self._norm_index:
            return self._cache[self._norm_index[norm]]

        # Substring match: search for plugins containing the query
        for cached_key, data in self._cache.items():
            if key in cached_key or cached_key in key:
                return data

        return None

    def search_plugins_for_role(
        self, role: str, genre: str | None = None
    ) -> list[dict[str, Any]]:
        """Search plugins by role/category and optionally filter by genre.

        Args:
            role: Plugin role (e.g. 'eq', 'compressor', 'reverb', 'delay').
            genre: Optional genre key (e.g. 'trap', 'rnb', 'pop').

        Returns:
            List of matching plugin dicts.
        """
        self._ensure_loaded()

        role_lower = role.lower()
        # Map common role names to category keywords
        role_aliases: dict[str, list[str]] = {
            "eq": ["eq", "equalizer"],
            "compressor": ["compressor", "limiter", "dynamics"],
            "compression": ["compressor", "limiter", "dynamics"],
            "reverb": ["reverb"],
            "delay": ["delay"],
            "saturation": ["saturation"],
            "distortion": ["distortion", "saturation"],
            "de-esser": ["deesser"],
            "deesser": ["deesser"],
            "modulation": ["modulation"],
            "filter": ["filter"],
            "synth": ["synth"],
            "mastering": ["mastering"],
        }
        search_terms = role_aliases.get(role_lower, [role_lower])

        results = []
        for data in self._cache.values():
            cat = data.get("category", "").lower()
            # Match by category
            if any(term in cat for term in search_terms):
                if genre:
                    # Filter by genre presence in genres field or genre_tricks
                    genre_lower = genre.lower()
                    genres_text = data.get("genres", "").lower()
                    has_genre_trick = genre_lower in str(data.get("genre_tricks", {})).lower()
                    best_use = data.get("best_use", "").lower()
                    if genre_lower not in genres_text and not has_genre_trick and genre_lower not in best_use:
                        continue
                results.append(data)

        return results

    def get_genre_settings(
        self, plugin_name: str, genre: str
    ) -> dict[str, str] | None:
        """Get genre-specific settings for a plugin.

        Args:
            plugin_name: Plugin name (supports fuzzy matching).
            genre: Genre key (e.g. 'trap', 'rnb', 'dark_rnb').

        Returns:
            Dict with genre-specific tip/settings string, or None.
        """
        info = self.get_plugin_info(plugin_name)
        if info is None:
            return None

        tricks = info.get("genre_tricks", {})
        if not tricks:
            return None

        genre_lower = genre.lower()
        # Direct match
        if genre_lower in tricks:
            return {"genre": genre, "tip": tricks[genre_lower]}

        # Partial match (dark_rnb → rnb)
        for trick_genre, tip in tricks.items():
            if trick_genre in genre_lower or genre_lower in trick_genre:
                return {"genre": genre, "tip": tip}

        return None

    def list_categories(self) -> list[str]:
        """List all categories found in KB files."""
        self._ensure_loaded()
        return list(self._categories)

    def list_all_plugins(self) -> list[str]:
        """List all plugin names in KB."""
        self._ensure_loaded()
        return [data["name"] for data in self._cache.values()]

    def count(self) -> int:
        """Return total number of plugins in KB."""
        self._ensure_loaded()
        return len(self._cache)
