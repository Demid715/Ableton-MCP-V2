"""PresetRecord — unified format for all preset parsers."""

from dataclasses import dataclass, field


@dataclass
class PresetRecord:
    """A single preset entry from any source.

    Attributes:
        id: Unique ID, format "plugin__preset_name" (lowercase, spaces→_).
        name: Display name of the preset.
        plugin: Plugin name (e.g. "Omnisphere", "Serum").
        category: Sound category (pad, bass, lead, keys, drums, fx, arp, etc.).
        subcategory: More specific category (ambient, analog, etc.).
        library: Library/bank name (e.g. "Omnisphere Library", "Factory").
        description: Rich text description for embedding.
        tags: Extra tags for filtering.
        source_path: Path to the source file.
    """

    id: str
    name: str
    plugin: str
    category: str = ""
    subcategory: str = ""
    library: str = ""
    description: str = ""
    tags: list[str] = field(default_factory=list)
    source_path: str = ""

    def to_dict(self) -> dict[str, str | list[str]]:
        """Convert to dict for ChromaDB metadata."""
        return {
            "id": self.id,
            "name": self.name,
            "plugin": self.plugin,
            "category": self.category,
            "subcategory": self.subcategory,
            "library": self.library,
            "source_path": self.source_path,
        }

    def to_metadata(self) -> dict[str, str]:
        """Metadata dict for ChromaDB (strings only)."""
        meta: dict[str, str] = {
            "name": self.name,
            "plugin": self.plugin,
        }
        if self.category:
            meta["category"] = self.category
        if self.subcategory:
            meta["subcategory"] = self.subcategory
        if self.library:
            meta["library"] = self.library
        return meta
