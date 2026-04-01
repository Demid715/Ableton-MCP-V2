"""Parsers for remaining plugins.

ANA2, Curve2, BIAS, LABS, Alchemy, Guitar Rig, SubLab, XO,
Valhalla, Soundtoys, Softube.

Each function scans a specific plugin's preset format and returns PresetRecords.
"""

import json
import os
import re
import sqlite3
from pathlib import Path

from src.shared.logger import get_logger
from src.sound_catalog.preset_record import PresetRecord

logger = get_logger(__name__)


def _make_id(prefix: str, name: str) -> str:
    p = re.sub(r"[^\w]", "", prefix.lower())
    n = re.sub(r"[^\w\s-]", "", name.lower())
    n = re.sub(r"\s+", "_", n.strip())
    return f"{p}__{n}"


# -----------------------------------------------------------------------
# Sonic Academy ANA 2 (.SndPr + .xml presets)
# -----------------------------------------------------------------------

ANA2_SEARCH_PATHS = [
    Path(r"E:\Music\Slate.Digital.ANA2.Ultra.Bundle.v2.0.99-R2R\Sonic Academy\ANA 2\Presets"),
    Path(r"C:\ProgramData\Sonic Academy\ANA 2\Presets"),
    Path.home() / "Documents" / "Sonic Academy" / "ANA 2" / "Presets",
]

ANA2_CATEGORY_MAP: dict[str, str] = {
    "acid": "lead", "bass": "bass", "fx": "fx", "keys": "keys",
    "leads": "lead", "pads": "pad", "plucks": "lead", "poly": "lead",
    "sequence": "arp", "stabs": "lead", "strings": "pad", "wubs": "bass",
    "chords": "arp", "arps": "arp",
}


def scan_ana2(search_paths: list[Path] | None = None) -> list[PresetRecord]:
    """Scan ANA 2 .SndPr and .xml presets."""
    paths = search_paths or ANA2_SEARCH_PATHS
    records: list[PresetRecord] = []
    seen: set[str] = set()

    for base in paths:
        if not base.exists():
            continue

        for root, _dirs, files in os.walk(str(base)):
            for fn in sorted(files):
                ext = fn.lower().rsplit(".", 1)[-1] if "." in fn else ""
                if ext not in ("sndpr", "xml"):
                    continue

                name = fn.rsplit(".", 1)[0]
                rid = _make_id("ana2", name)
                if rid in seen:
                    continue
                seen.add(rid)

                # Category from folder
                rel_parts = [p.lower() for p in Path(root).relative_to(base).parts]
                category = "lead"
                for part in rel_parts:
                    if part in ANA2_CATEGORY_MAP:
                        category = ANA2_CATEGORY_MAP[part]
                        break

                records.append(PresetRecord(
                    id=rid,
                    name=name,
                    plugin="ANA 2",
                    category=category,
                    library="Sonic Academy",
                    description=f"{name}, ANA 2, Sonic Academy, {category}",
                    source_path=os.path.join(root, fn),
                ))

    logger.info("Scanned %d ANA 2 presets", len(records))
    return records


# -----------------------------------------------------------------------
# Cableguys Curve 2 (SQLite presets.db)
# -----------------------------------------------------------------------

CURVE2_SEARCH_PATHS = [
    Path.home() / "AppData" / "Roaming" / "Cableguys" / "Curve" / "3curve2",
]

CURVE2_TAG_MAP: dict[str, str] = {
    "bass": "bass", "lead": "lead", "pad": "pad", "key": "keys",
    "keys": "keys", "arp": "arp", "synth": "lead", "fx": "fx",
    "pluck": "lead", "drum": "drums",
}


def scan_curve2(search_paths: list[Path] | None = None) -> list[PresetRecord]:
    """Scan Curve 2 presets from SQLite database."""
    paths = search_paths or CURVE2_SEARCH_PATHS
    records: list[PresetRecord] = []

    for base in paths:
        db_path = base / "presets" / "presets.db"
        if not db_path.exists():
            continue

        try:
            conn = sqlite3.connect(str(db_path))
            rows = conn.execute(
                "SELECT hash, name, author, community_tag FROM presets_4"
            ).fetchall()
            conn.close()
        except Exception as e:
            logger.warning("Failed to read Curve2 DB %s: %s", db_path, e)
            continue

        for preset_hash, name, author, tag in rows:
            if not name:
                continue
            rid = _make_id("curve2", name)

            category = "lead"
            if tag:
                tag_lower = tag.lower()
                category = CURVE2_TAG_MAP.get(tag_lower, tag_lower)

            desc_parts = [name, "Curve 2", "Cableguys"]
            if category:
                desc_parts.append(category)
            if author:
                desc_parts.append(f"by {author}")

            records.append(PresetRecord(
                id=rid,
                name=name,
                plugin="Curve 2",
                category=category,
                library="Cableguys",
                description=", ".join(desc_parts),
                source_path=str(db_path),
            ))

    logger.info("Scanned %d Curve 2 presets", len(records))
    return records


# -----------------------------------------------------------------------
# Positive Grid BIAS FX / AMP (.json presets)
# -----------------------------------------------------------------------

BIAS_SEARCH_PATHS = [
    Path(r"E:\Music\Positive Grid - BIAS FX 2 Elite 2.1.9.4900"),
    Path(r"E:\Music\Positive.Grid.BIAS.AMP.2.2.10.1450"),
    Path(r"C:\ProgramData\Positive Grid"),
]


def scan_bias(search_paths: list[Path] | None = None) -> list[PresetRecord]:
    """Scan Positive Grid BIAS FX/AMP JSON presets."""
    paths = search_paths or BIAS_SEARCH_PATHS
    records: list[PresetRecord] = []
    seen: set[str] = set()

    for base in paths:
        if not base.exists():
            continue

        # Determine plugin from path
        base_lower = str(base).lower()
        if "bias fx" in base_lower or "bias_fx" in base_lower:
            plugin = "BIAS FX 2"
        elif "bias_amp" in base_lower or "bias amp" in base_lower:
            plugin = "BIAS AMP 2"
        else:
            plugin = "BIAS"

        for root, _dirs, files in os.walk(str(base)):
            for fn in sorted(files):
                if not fn.lower().endswith(".json"):
                    continue

                filepath = os.path.join(root, fn)
                name = fn[:-5]

                # Try to get name from JSON
                try:
                    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
                        data = json.loads(f.read())
                    if isinstance(data, dict) and "name" in data:
                        name = data["name"]
                except (json.JSONDecodeError, OSError):
                    pass

                rid = _make_id(plugin, name)
                if rid in seen:
                    continue
                seen.add(rid)

                records.append(PresetRecord(
                    id=rid,
                    name=name,
                    plugin=plugin,
                    category="amp",
                    library="Positive Grid",
                    description=f"{name}, {plugin}, Positive Grid, guitar amp",
                    source_path=filepath,
                ))

    logger.info("Scanned %d BIAS presets", len(records))
    return records


# -----------------------------------------------------------------------
# Spitfire Audio LABS (.zpreset)
# -----------------------------------------------------------------------

LABS_SEARCH_PATHS = [
    Path(r"E:\Music\Spitfire Audio"),
    Path.home() / "AppData" / "Local" / "Spitfire Audio",
]


def scan_labs(search_paths: list[Path] | None = None) -> list[PresetRecord]:
    """Scan Spitfire LABS .zpreset files."""
    paths = search_paths or LABS_SEARCH_PATHS
    records: list[PresetRecord] = []
    seen: set[str] = set()

    for base in paths:
        if not base.exists():
            continue

        for root, _dirs, files in os.walk(str(base)):
            for fn in sorted(files):
                if not fn.lower().endswith(".zpreset"):
                    continue

                name = fn[:-8]  # strip .zpreset
                rid = _make_id("labs", name)
                if rid in seen:
                    continue
                seen.add(rid)

                # Get instrument name from path
                rel = Path(root).relative_to(base)
                parts = list(rel.parts)
                instrument = ""
                for part in parts:
                    if part.startswith("LABS"):
                        instrument = part.replace("LABS", "").strip(" -_")
                        break

                category = "keys"  # LABS is mostly sampled instruments
                if any(w in name.lower() for w in ["drum", "perc"]):
                    category = "drums"
                elif any(w in name.lower() for w in ["string", "cello", "violin"]):
                    category = "pad"
                elif any(w in name.lower() for w in ["choir", "vocal"]):
                    category = "vocal"

                desc = f"{name}, LABS {instrument}, Spitfire Audio".rstrip(", ")

                records.append(PresetRecord(
                    id=rid,
                    name=name,
                    plugin="LABS",
                    category=category,
                    subcategory=instrument,
                    library="Spitfire Audio",
                    description=desc,
                    source_path=os.path.join(root, fn),
                ))

    logger.info("Scanned %d LABS presets", len(records))
    return records


# -----------------------------------------------------------------------
# Camel Audio Alchemy (.fxb banks)
# -----------------------------------------------------------------------

ALCHEMY_SEARCH_PATHS = [
    Path(r"C:\ProgramData\Camel Audio"),
    Path(r"E:\Music\Camel Audio ALL 04.2017"),
]


def scan_alchemy(search_paths: list[Path] | None = None) -> list[PresetRecord]:
    """Scan Camel Audio Alchemy .fxb banks."""
    paths = search_paths or ALCHEMY_SEARCH_PATHS
    records: list[PresetRecord] = []
    seen: set[str] = set()

    for base in paths:
        if not base.exists():
            continue

        for root, _dirs, files in os.walk(str(base)):
            for fn in sorted(files):
                if not fn.lower().endswith((".fxb", ".acp")):
                    continue

                name = fn.rsplit(".", 1)[0]
                rid = _make_id("alchemy", name)
                if rid in seen:
                    continue
                seen.add(rid)

                # Category from folder
                rel = Path(root).relative_to(base)
                parts = [p.lower() for p in rel.parts]
                category = "lead"
                for part in parts:
                    if "pad" in part:
                        category = "pad"
                    elif "bass" in part:
                        category = "bass"
                    elif "lead" in part:
                        category = "lead"
                    elif "arp" in part:
                        category = "arp"
                    elif "key" in part:
                        category = "keys"

                records.append(PresetRecord(
                    id=rid,
                    name=name,
                    plugin="Alchemy",
                    category=category,
                    library="Camel Audio",
                    description=f"{name}, Alchemy, Camel Audio, {category}",
                    source_path=os.path.join(root, fn),
                ))

    logger.info("Scanned %d Alchemy presets", len(records))
    return records


# -----------------------------------------------------------------------
# Native Instruments Guitar Rig 7 (.ngrr rack presets)
# -----------------------------------------------------------------------

GUITAR_RIG_SEARCH_PATHS = [
    Path(r"C:\Program Files\Common Files\Native Instruments\Guitar Rig 7"),
    Path(r"C:\Program Files\Common Files\Native Instruments\Guitar Rig 6"),
]


def scan_guitar_rig(search_paths: list[Path] | None = None) -> list[PresetRecord]:
    """Scan Guitar Rig .ngrr rack presets and .ngrc component presets."""
    paths = search_paths or GUITAR_RIG_SEARCH_PATHS
    records: list[PresetRecord] = []
    seen: set[str] = set()

    for base in paths:
        if not base.exists():
            continue

        # Detect version from path
        base_name = base.name
        plugin = "Guitar Rig 7" if "7" in base_name else "Guitar Rig 6" if "6" in base_name else "Guitar Rig"

        # Scan Rack Presets (.ngrr) — full signal chain presets
        rack_dir = base / "Rack Presets"
        if rack_dir.exists():
            for root, _dirs, files in os.walk(str(rack_dir)):
                for fn in sorted(files):
                    if not fn.lower().endswith(".ngrr"):
                        continue

                    name = fn[:-5]  # strip .ngrr
                    rid = _make_id("guitarrig", name)
                    if rid in seen:
                        continue
                    seen.add(rid)

                    # Check if LE preset
                    is_le = "LE" in Path(root).relative_to(rack_dir).parts
                    subcategory = "LE" if is_le else ""

                    records.append(PresetRecord(
                        id=rid,
                        name=name,
                        plugin=plugin,
                        category="amp",
                        subcategory=subcategory,
                        library="Native Instruments",
                        description=f"{name}, {plugin}, Native Instruments, guitar amp rack",
                        source_path=os.path.join(root, fn),
                    ))

        # Scan Component Presets (.ngrc) — individual effect presets
        comp_dir = base / "Component Presets"
        if comp_dir.exists():
            for root, _dirs, files in os.walk(str(comp_dir)):
                for fn in sorted(files):
                    if not fn.lower().endswith(".ngrc"):
                        continue

                    name = fn[:-5]  # strip .ngrc
                    rid = _make_id("guitarrig", name)
                    if rid in seen:
                        continue
                    seen.add(rid)

                    # Component name from parent folder
                    component = Path(root).name

                    records.append(PresetRecord(
                        id=rid,
                        name=name,
                        plugin=plugin,
                        category="amp",
                        subcategory=component,
                        library="Native Instruments",
                        description=f"{name}, {plugin} {component}, Native Instruments, guitar effect",
                        source_path=os.path.join(root, fn),
                    ))

    logger.info("Scanned %d Guitar Rig presets", len(records))
    return records


# -----------------------------------------------------------------------
# FAW SubLab (.arcl patches + SQLite samples)
# -----------------------------------------------------------------------

SUBLAB_SEARCH_PATHS = [
    Path(r"C:\Program Files\FAW\SubLab"),
]


def scan_sublab(search_paths: list[Path] | None = None) -> list[PresetRecord]:
    """Scan SubLab .arcl patches."""
    paths = search_paths or SUBLAB_SEARCH_PATHS
    records: list[PresetRecord] = []
    seen: set[str] = set()

    for base in paths:
        patches_dir = base / "Patches"
        if not patches_dir.exists():
            continue

        for root, _dirs, files in os.walk(str(patches_dir)):
            for fn in sorted(files):
                if not fn.lower().endswith(".arcl"):
                    continue

                name = fn[:-5]  # strip .arcl
                rid = _make_id("sublab", name)
                if rid in seen:
                    continue
                seen.add(rid)

                # Bank name from parent folder
                bank = Path(root).name

                records.append(PresetRecord(
                    id=rid,
                    name=name,
                    plugin="SubLab",
                    category="bass",
                    subcategory=bank,
                    library="Future Audio Workshop",
                    description=f"{name}, SubLab, {bank}, sub bass",
                    source_path=os.path.join(root, fn),
                ))

    logger.info("Scanned %d SubLab presets", len(records))
    return records


# -----------------------------------------------------------------------
# XLN Audio XO (SQLite sample database)
# -----------------------------------------------------------------------

XO_SEARCH_PATHS = [
    Path.home() / "Documents" / "XO" / "00100" / "Data",
]

XO_CATEGORY_MAP: dict[str, str] = {
    "kick": "drums", "snare": "drums", "perc": "drums",
    "hhc": "drums", "hho": "drums", "clap": "drums",
    "tom": "drums", "cymbal": "drums", "fx": "fx",
}


def scan_xo(search_paths: list[Path] | None = None) -> list[PresetRecord]:
    """Scan XO drum samples from SQLite database."""
    paths = search_paths or XO_SEARCH_PATHS
    records: list[PresetRecord] = []

    for base in paths:
        db_path = base / "sample.db"
        if not db_path.exists():
            continue

        try:
            conn = sqlite3.connect(str(db_path))
            rows = conn.execute(
                "SELECT filename, category, product FROM samples"
            ).fetchall()
            conn.close()
        except Exception as e:
            logger.warning("Failed to read XO DB %s: %s", db_path, e)
            continue

        for filename, xo_cat, product in rows:
            if not filename:
                continue

            # Strip extension for name
            name = filename.rsplit(".", 1)[0] if "." in filename else filename
            rid = _make_id("xo", name)

            cat_lower = (xo_cat or "").lower()
            category = XO_CATEGORY_MAP.get(cat_lower, "drums")
            subcategory = xo_cat or ""

            records.append(PresetRecord(
                id=rid,
                name=name,
                plugin="XO",
                category=category,
                subcategory=subcategory,
                library="XLN Audio",
                description=f"{name}, XO, XLN Audio, {subcategory} drum sample",
                source_path=str(db_path),
            ))

    logger.info("Scanned %d XO samples", len(records))
    return records


# -----------------------------------------------------------------------
# Valhalla DSP (.vpreset files)
# -----------------------------------------------------------------------

VALHALLA_SEARCH_PATHS = [
    Path(r"C:\ProgramData\Valhalla DSP, LLC"),
]

VALHALLA_CATEGORY_MAP: dict[str, str] = {
    "echoes": "delay", "reverbs": "reverb", "phasers": "fx",
    "pitch": "fx", "sfx": "fx", "shimmers": "reverb",
    "ambiences": "reverb", "chambers": "reverb", "chaotic": "fx",
    "gated reverbs": "reverb", "halls": "reverb", "huge spaces": "reverb",
    "plates": "reverb", "rooms": "reverb", "sanctuary": "reverb",
}


def scan_valhalla(search_paths: list[Path] | None = None) -> list[PresetRecord]:
    """Scan Valhalla DSP .vpreset files."""
    paths = search_paths or VALHALLA_SEARCH_PATHS
    records: list[PresetRecord] = []
    seen: set[str] = set()

    for base in paths:
        if not base.exists():
            continue

        for root, _dirs, files in os.walk(str(base)):
            for fn in sorted(files):
                if not fn.lower().endswith(".vpreset"):
                    continue

                name = fn[:-8]  # strip .vpreset
                filepath = os.path.join(root, fn)

                # Detect plugin from path (ValhallaDelay, ValhallaVintageVerb)
                rel_parts = Path(root).relative_to(base).parts
                plugin = "Valhalla"
                for part in rel_parts:
                    if part.startswith("Valhalla"):
                        # "ValhallaDelay" -> "Valhalla Delay"
                        raw = part.replace("Valhalla", "")
                        plugin = f"Valhalla {raw}" if raw else "Valhalla"
                        break

                rid = _make_id(plugin, name)
                if rid in seen:
                    continue
                seen.add(rid)

                # Category from folder structure
                category = "reverb"
                for part in rel_parts:
                    lower = part.lower()
                    if lower in VALHALLA_CATEGORY_MAP:
                        category = VALHALLA_CATEGORY_MAP[lower]
                        break

                # Subcategory from deepest folder
                subcategory = ""
                if len(rel_parts) >= 3:
                    subcategory = rel_parts[-1]

                records.append(PresetRecord(
                    id=rid,
                    name=name,
                    plugin=plugin,
                    category=category,
                    subcategory=subcategory,
                    library="Valhalla DSP",
                    description=f"{name}, {plugin}, Valhalla DSP, {category}",
                    source_path=filepath,
                ))

    logger.info("Scanned %d Valhalla presets", len(records))
    return records


# -----------------------------------------------------------------------
# Soundtoys (.toy presets)
# -----------------------------------------------------------------------

SOUNDTOYS_SEARCH_PATHS = [
    Path(r"C:\Users\Public\Documents\Soundtoys\Soundtoys 5"),
]

SOUNDTOYS_PLUGIN_MAP: dict[str, str] = {
    "crystallizer": "fx", "decapitator": "saturation",
    "devil-loc": "saturation", "devil-loc deluxe": "saturation",
    "echoboy": "delay", "effectrack": "fx",
    "filterfreak1": "fx", "filterfreak2": "fx",
    "little alterboy": "fx", "little microshift": "fx",
    "little primaltap": "delay", "little radiator": "saturation",
    "microshift": "fx", "panman": "fx",
    "phasemistress": "fx", "primaltap": "delay",
    "radiator": "saturation", "tremolator": "fx",
}


def scan_soundtoys(search_paths: list[Path] | None = None) -> list[PresetRecord]:
    """Scan Soundtoys .toy preset files."""
    paths = search_paths or SOUNDTOYS_SEARCH_PATHS
    records: list[PresetRecord] = []
    seen: set[str] = set()

    for base in paths:
        if not base.exists():
            continue

        for root, _dirs, files in os.walk(str(base)):
            for fn in sorted(files):
                if not fn.lower().endswith(".toy"):
                    continue

                name = fn[:-4]  # strip .toy

                # Plugin from parent folder
                rel_parts = Path(root).relative_to(base).parts
                plugin_folder = rel_parts[0] if rel_parts else ""
                plugin = f"Soundtoys {plugin_folder}" if plugin_folder else "Soundtoys"

                rid = _make_id(plugin_folder or "soundtoys", name)
                if rid in seen:
                    continue
                seen.add(rid)

                category = SOUNDTOYS_PLUGIN_MAP.get(
                    plugin_folder.lower(), "fx"
                )

                # Subcategory from deeper folders
                subcategory = rel_parts[1] if len(rel_parts) > 1 else ""

                records.append(PresetRecord(
                    id=rid,
                    name=name,
                    plugin=plugin,
                    category=category,
                    subcategory=subcategory,
                    library="Soundtoys",
                    description=f"{name}, {plugin}, Soundtoys, {category}",
                    source_path=os.path.join(root, fn),
                ))

    logger.info("Scanned %d Soundtoys presets", len(records))
    return records


# -----------------------------------------------------------------------
# Softube (.softubebundle JSON presets)
# -----------------------------------------------------------------------

SOFTUBE_SEARCH_PATHS = [
    Path(r"C:\ProgramData\Softube\Presets"),
]


def scan_softube(search_paths: list[Path] | None = None) -> list[PresetRecord]:
    """Scan Softube .softubebundle JSON preset files."""
    paths = search_paths or SOFTUBE_SEARCH_PATHS
    records: list[PresetRecord] = []

    for base in paths:
        if not base.exists():
            continue

        for fn in sorted(os.listdir(str(base))):
            if not fn.endswith(".softubebundle"):
                continue

            filepath = base / fn
            plugin = fn.replace(".softubebundle", "")

            try:
                with open(str(filepath), "r", encoding="utf-8", errors="replace") as f:
                    data = json.loads(f.read())
            except (json.JSONDecodeError, OSError) as e:
                logger.warning("Failed to parse Softube bundle %s: %s", fn, e)
                continue

            preset_list = data.get("PresetList", [])
            for preset in preset_list:
                name = preset.get("PresetName", "")
                if not name:
                    continue

                rid = _make_id("softube", f"{plugin} {name}")
                tags = preset.get("Tags", [])
                description_text = preset.get("Description", "")

                # Guess category from tags
                category = "fx"
                tag_lower = " ".join(t.lower() for t in tags)
                if "compression" in tag_lower or "compressor" in tag_lower:
                    category = "compressor"
                elif "reverb" in tag_lower:
                    category = "reverb"
                elif "eq" in tag_lower:
                    category = "eq"
                elif "saturation" in tag_lower or "distortion" in tag_lower:
                    category = "saturation"

                desc_parts = [name, f"Softube {plugin}"]
                if tags:
                    desc_parts.append(", ".join(tags[:3]))
                if description_text:
                    # First sentence only
                    first = description_text.split("\n")[0].strip()
                    if first:
                        desc_parts.append(first)

                records.append(PresetRecord(
                    id=rid,
                    name=name,
                    plugin=f"Softube {plugin}",
                    category=category,
                    library="Softube",
                    tags=tags,
                    description=", ".join(desc_parts),
                    source_path=str(filepath),
                ))

    logger.info("Scanned %d Softube presets", len(records))
    return records
