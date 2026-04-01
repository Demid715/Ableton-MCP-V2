# AbletonMCP v2 — AI Music Producer Agent

> **"Suno, but inside Ableton"** — Autonomous AI agent that fully controls Ableton Live 11 through 177 MCP tools.

An MCP (Model Context Protocol) server that gives Claude direct control over Ableton Live 11 — from loading plugins and selecting presets to tweaking every knob, arranging tracks, and analyzing the final mix. Built for [Claude Code](https://claude.com/claude-code).

---

## What It Does

AbletonMCP turns Claude into a full music production assistant:

- **Load any preset** — Semantic search across 67,000 presets → auto-load via MIDI
- **Tweak every knob** — 92 Serum parameters mapped to MIDI CC, controllable by name
- **Generate MIDI** — Drums, bass, chords, melodies for 10 genres
- **Arrange tracks** — Write clips and automation directly to .als files
- **Analyze audio** — Real-time spectrum, loudness (LUFS), key detection, beat tracking
- **Mix & master** — AI-suggested signal chains based on 404-plugin knowledge base

### Example Workflow

```
User: "Make a dark R&B beat in the style of The Weeknd"

Claude:
1. Creates track plan (BPM 95, Key Cm, 8 tracks)
2. Searches 67K presets → selects best sounds per track
3. Loads Serum on bass track → picks "Dark Reese" preset via MIDI
4. Tweaks Filter Cutoff to 40, adds Reverb at 70%
5. Generates drum pattern, bassline, chord progression
6. Arranges into Intro → Verse → Chorus → Verse → Chorus → Outro
7. Analyzes mix → suggests EQ and compression adjustments
```

---

## Architecture

```
Claude Code (Opus 4)
    │ stdio (MCP protocol)
    ▼
Unified MCP Server (Python) ─── 177 tools
    │
    ├── Ableton Control (61 tools)
    │   └── OSC → AbletonOSC M4L → Ableton Live 11
    │       Transport, tracks, clips, mixer, browser API,
    │       clip automation, MIDI generators (10 genres)
    │
    ├── ALS Editor (14 tools)
    │   └── Direct .als XML editing → Arrangement View
    │       MIDI clips, automation envelopes, markers, loop regions
    │
    ├── Audio Analysis (32 tools)
    │   └── WASAPI → VoiceMeeter → librosa/numpy
    │       Spectrum, LUFS, key/scale detection, beat tracking,
    │       phase analysis, stereo width, A/B comparison
    │
    ├── MIDI CC Bridge (6 tools)
    │   └── python-rtmidi → loopMIDI virtual port
    │       CC send, Program Change, parameter sweeps
    │
    ├── Preset Loader (11 tools)
    │   └── ChromaDB search → CC0+PC preset switch → CC parameter control
    │       92 Serum parameters, 458 presets across 9 banks
    │
    ├── Plugin Intelligence (35 tools)
    │   └── SQLite catalog (514 plugins) + Knowledge Base (404 plugins)
    │       Genre-specific recommendations, signal chain suggestions
    │
    ├── Sound Catalog (18 tools)
    │   └── ChromaDB with 67,000 presets from 22 parsers
    │       Semantic search, reference matching, plugin affinity
    │
    └── Orchestrator (library)
        └── Track Builder + Sound Selector + Arrangement Templates + Refiner
            Autonomous track creation pipeline
```

---

## Key Features

### Preset Loading (Autonomous Pipeline)
```python
# Search → Find → Load → Tweak — fully autonomous
preset_search_and_load("dark aggressive bass", "Serum")
preset_set_param("Serum", "Filter_Cutoff", 40)
preset_sweep_param("Serum", "Reverb_Mix", start=0, end=100, duration_ms=2000)
```

### 92 Serum Parameters Under MIDI CC Control
Every tweakable knob in Serum — oscillators, filters, envelopes, LFOs, and all FX (reverb, delay, chorus, phaser, flanger, distortion, EQ, compressor, hyper, dimension) — mapped via a reverse-engineered `.mmp` binary format.

### Sound Catalog — 67,000 Presets
22 specialized parsers extract presets from: NKS, Omnisphere, Serum, u-he, FabFilter, Eventide, Soundtoys, Output, Melda, Valhalla, iZotope, oeksound, kiloHearts, ANA 2, and more. All indexed in ChromaDB for semantic vector search.

### Knowledge Base — 404 Plugins
Expert-level documentation for each plugin: sound character, key parameters, genre-specific tricks (Dark R&B, Trap, Drill, Pop, Neo-Soul), signal chain placement, and alternatives.

### Audio Analysis
Real-time capture and analysis: spectrum balance, LUFS loudness, key/scale detection, tempo/beat tracking, phase correlation, stereo width, clipping detection, and mastering readiness metrics.

### Genre Templates
10 built-in genres with BPM ranges, key signatures, track configurations, drum patterns, and mixing profiles:

| Genre | BPM | Style |
|-------|-----|-------|
| Dark R&B | 80-110 | The Weeknd, atmospheric |
| Trap | 130-160 | Aggressive 808, fast hats |
| Drill (UK) | 140-150 | Sliding 808, rapid hi-hats |
| Neo Soul | 75-100 | Extended chords, Rhodes |
| Pop | 100-130 | Bright, clean, Auto-Tune |
| Lo-fi Hip Hop | 70-90 | Dusty, vinyl, chill |
| House | 120-130 | 4-on-floor, groovy |
| Afrobeats | 100-115 | Polyrhythmic, log drum |
| Reggaeton | 85-100 | Dembow rhythm |
| Modern R&B | 85-115 | Smooth, bouncy |

---

## Tech Stack

- **Python 3.11** — MCP server, audio processing, MIDI
- **MCP SDK** — Claude ↔ Server communication
- **python-osc** — OSC protocol for Ableton control
- **python-rtmidi** — MIDI CC for VST parameter control
- **ChromaDB** — Vector database for 67K preset search
- **librosa + numpy** — Audio analysis and feature extraction
- **lxml** — .als XML parsing and editing
- **SQLite** — Plugin catalog (514 plugins)

## Requirements

- Ableton Live 11 Suite (Windows)
- [AbletonOSC](https://github.com/ideoforms/AbletonOSC) — Max for Live device
- [loopMIDI](https://www.tobias-erichsen.de/software/loopmidi.html) — Virtual MIDI port
- VoiceMeeter Banana — Audio routing for analysis
- Python 3.11+

## Setup

```bash
pip install -r requirements.txt  # or: pip install -e .
python -m src.server             # Start MCP server
```

Configure in Claude Code's MCP settings to connect.

---

## Test Suite

```
2100+ tests — all green
├── Unit tests for all 7 modules
├── Prelaunch validation (100 tests)
│   ├── Tool registry completeness (177 tools)
│   ├── Module import chains
│   ├── Database schema validation
│   └── E2E workflow smoke tests
├── Ruff — clean
└── Mypy — clean
```

---

## Development Timeline

| Phase | What | Tools |
|-------|------|-------|
| V1 | Core control + Audio + Plugins | 115 |
| V2 Phase 1-2 | Browser API + .als Editor | 75 |
| V2 Phase 3 | MIDI CC Bridge | 6 |
| V2 Phase 4 | Sound Catalog (ChromaDB) | 18 |
| V2 Phase 5 | Orchestrator | library |
| V2 Phase 6 | Test suite + docs | — |
| V3 | Preset Loader + CC Control | 11 |
| **Total** | | **177 tools** |

---

## License

This project is for personal/educational use. Not affiliated with Ableton AG or Xfer Records.

---
