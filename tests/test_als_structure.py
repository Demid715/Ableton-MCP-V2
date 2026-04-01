"""Tests for Task 8: .als Structure Reader.

Tests verify:
1. als_get_structure reads all tracks with types (midi/audio/return/master)
2. Clips have position/length/name
3. Devices on tracks are enumerated
4. Tempo reads correctly
5. Time signature reads correctly
"""

import gzip
from pathlib import Path

import pytest

from src.als_editor.parser import als_read
from src.als_editor.structure import als_get_structure

# ---------------------------------------------------------------------------
# Realistic Ableton Live 11 .als XML fixture (MajorVersion=5)
# Includes: 2 MIDI tracks, 1 Audio track, 1 Return track, Master track
# With arrangement clips, session clips, devices, tempo, time signature
# ---------------------------------------------------------------------------
FULL_ALS_XML = b"""\
<?xml version="1.0" encoding="UTF-8"?>
<Ableton MajorVersion="5" MinorVersion="11.0.12" SchemaChangeCount="3" Creator="Ableton Live 11.0.12">
    <LiveSet>
        <Tracks>
            <MidiTrack Id="3">
                <Name><EffectiveName Value="Drums"/></Name>
                <ColorIndex Value="13"/>
                <DeviceChain>
                    <DeviceChain>
                        <Devices>
                            <DrumGroupDevice Id="0">
                                <Name><EffectiveName Value="Drum Rack"/></Name>
                                <On><Manual Value="true"/></On>
                            </DrumGroupDevice>
                        </Devices>
                    </DeviceChain>
                    <MainSequencer>
                        <ClipTimeable>
                            <ArrangerAutomation>
                                <Events>
                                    <MidiClip Id="10" Time="0">
                                        <Name Value="Intro Drums"/>
                                        <CurrentStart Value="0"/>
                                        <CurrentEnd Value="16"/>
                                    </MidiClip>
                                    <MidiClip Id="11" Time="16">
                                        <Name Value="Verse Drums"/>
                                        <CurrentStart Value="16"/>
                                        <CurrentEnd Value="48"/>
                                    </MidiClip>
                                </Events>
                            </ArrangerAutomation>
                        </ClipTimeable>
                        <ClipSlotList>
                            <ClipSlot>
                                <ClipSlot>
                                    <Value>
                                        <MidiClip Id="20" Time="0">
                                            <Name Value="Session Drums"/>
                                            <CurrentStart Value="0"/>
                                            <CurrentEnd Value="8"/>
                                        </MidiClip>
                                    </Value>
                                </ClipSlot>
                            </ClipSlot>
                            <ClipSlot/>
                        </ClipSlotList>
                    </MainSequencer>
                </DeviceChain>
            </MidiTrack>
            <MidiTrack Id="4">
                <Name><EffectiveName Value="Bass 808"/></Name>
                <ColorIndex Value="5"/>
                <DeviceChain>
                    <DeviceChain>
                        <Devices>
                            <PluginDevice Id="1">
                                <Name><EffectiveName Value="Serum"/></Name>
                                <On><Manual Value="true"/></On>
                            </PluginDevice>
                            <Eq8 Id="2">
                                <Name><EffectiveName Value="EQ Eight"/></Name>
                                <On><Manual Value="true"/></On>
                            </Eq8>
                        </Devices>
                    </DeviceChain>
                    <MainSequencer>
                        <ClipTimeable>
                            <ArrangerAutomation>
                                <Events>
                                    <MidiClip Id="12" Time="0">
                                        <Name Value="Bass Line"/>
                                        <CurrentStart Value="0"/>
                                        <CurrentEnd Value="32"/>
                                    </MidiClip>
                                </Events>
                            </ArrangerAutomation>
                        </ClipTimeable>
                        <ClipSlotList/>
                    </MainSequencer>
                </DeviceChain>
            </MidiTrack>
            <AudioTrack Id="5">
                <Name><EffectiveName Value="Vocal"/></Name>
                <ColorIndex Value="20"/>
                <DeviceChain>
                    <DeviceChain>
                        <Devices>
                            <Compressor2 Id="3">
                                <Name><EffectiveName Value="Compressor"/></Name>
                                <On><Manual Value="true"/></On>
                            </Compressor2>
                        </Devices>
                    </DeviceChain>
                    <MainSequencer>
                        <ClipTimeable>
                            <ArrangerAutomation>
                                <Events>
                                    <AudioClip Id="13" Time="16">
                                        <Name Value="Vocal Take 1"/>
                                        <CurrentStart Value="16"/>
                                        <CurrentEnd Value="48"/>
                                    </AudioClip>
                                </Events>
                            </ArrangerAutomation>
                        </ClipTimeable>
                        <ClipSlotList/>
                    </MainSequencer>
                </DeviceChain>
            </AudioTrack>
            <ReturnTrack Id="6">
                <Name><EffectiveName Value="Reverb Bus"/></Name>
                <ColorIndex Value="0"/>
                <DeviceChain>
                    <DeviceChain>
                        <Devices>
                            <Reverb Id="4">
                                <Name><EffectiveName Value="Reverb"/></Name>
                                <On><Manual Value="true"/></On>
                            </Reverb>
                        </Devices>
                    </DeviceChain>
                    <MainSequencer>
                        <ClipSlotList/>
                    </MainSequencer>
                </DeviceChain>
            </ReturnTrack>
        </Tracks>
        <MasterTrack>
            <Name><EffectiveName Value="Master"/></Name>
            <DeviceChain>
                <Mixer>
                    <Tempo>
                        <Manual Value="95"/>
                    </Tempo>
                    <TimeSignature>
                        <TimeSignatures>
                            <RemoteableTimeSignature>
                                <Numerator Value="4"/>
                                <Denominator Value="4"/>
                            </RemoteableTimeSignature>
                        </TimeSignatures>
                    </TimeSignature>
                </Mixer>
                <DeviceChain>
                    <Devices>
                        <Limiter Id="5">
                            <Name><EffectiveName Value="Limiter"/></Name>
                            <On><Manual Value="true"/></On>
                        </Limiter>
                    </Devices>
                </DeviceChain>
            </DeviceChain>
        </MasterTrack>
    </LiveSet>
</Ableton>
"""


@pytest.fixture
def full_als(tmp_path: Path) -> Path:
    """Create a realistic .als file with tracks, clips, devices."""
    path = tmp_path / "full_project.als"
    with gzip.open(path, "wb") as f:
        f.write(FULL_ALS_XML)
    return path


@pytest.fixture
def structure(full_als: Path) -> dict:
    """Parsed structure from the full .als fixture."""
    tree = als_read(full_als)
    return als_get_structure(tree)


# ===========================================================================
# Test: Track reading
# ===========================================================================


class TestStructureReadsTracks:
    def test_track_count(self, structure):
        """4 tracks: 2 MIDI + 1 Audio + 1 Return."""
        assert len(structure["tracks"]) == 4

    def test_midi_tracks(self, structure):
        midi = [t for t in structure["tracks"] if t["type"] == "midi"]
        assert len(midi) == 2

    def test_audio_tracks(self, structure):
        audio = [t for t in structure["tracks"] if t["type"] == "audio"]
        assert len(audio) == 1

    def test_return_tracks(self, structure):
        returns = [t for t in structure["tracks"] if t["type"] == "return"]
        assert len(returns) == 1

    def test_track_names(self, structure):
        names = [t["name"] for t in structure["tracks"]]
        assert "Drums" in names
        assert "Bass 808" in names
        assert "Vocal" in names
        assert "Reverb Bus" in names

    def test_track_ids(self, structure):
        ids = [t["id"] for t in structure["tracks"]]
        assert "3" in ids
        assert "4" in ids

    def test_track_colors(self, structure):
        drums = next(t for t in structure["tracks"] if t["name"] == "Drums")
        assert drums["color"] == 13

    def test_master_track(self, structure):
        assert structure["master_track"] is not None
        assert structure["master_track"]["type"] == "master"
        assert structure["master_track"]["name"] == "Master"


# ===========================================================================
# Test: Clip reading
# ===========================================================================


class TestStructureReadsClips:
    def test_arrangement_clips_drums(self, structure):
        drums = next(t for t in structure["tracks"] if t["name"] == "Drums")
        arr_clips = drums["arrangement_clips"]
        assert len(arr_clips) == 2

    def test_arrangement_clip_position(self, structure):
        drums = next(t for t in structure["tracks"] if t["name"] == "Drums")
        clip0 = drums["arrangement_clips"][0]
        assert clip0["position"] == 0.0
        assert clip0["name"] == "Intro Drums"

    def test_arrangement_clip_length(self, structure):
        drums = next(t for t in structure["tracks"] if t["name"] == "Drums")
        clip0 = drums["arrangement_clips"][0]
        assert clip0["length"] == 16.0  # CurrentEnd(16) - Time(0)

    def test_arrangement_clip_second(self, structure):
        drums = next(t for t in structure["tracks"] if t["name"] == "Drums")
        clip1 = drums["arrangement_clips"][1]
        assert clip1["position"] == 16.0
        assert clip1["length"] == 32.0  # CurrentEnd(48) - Time(16)
        assert clip1["name"] == "Verse Drums"

    def test_audio_clip(self, structure):
        vocal = next(t for t in structure["tracks"] if t["name"] == "Vocal")
        assert len(vocal["arrangement_clips"]) == 1
        clip = vocal["arrangement_clips"][0]
        assert clip["name"] == "Vocal Take 1"
        assert clip["is_audio"] is True
        assert clip["is_midi"] is False

    def test_midi_clip_type(self, structure):
        drums = next(t for t in structure["tracks"] if t["name"] == "Drums")
        clip = drums["arrangement_clips"][0]
        assert clip["is_midi"] is True
        assert clip["type"] == "midi"

    def test_session_clips(self, structure):
        drums = next(t for t in structure["tracks"] if t["name"] == "Drums")
        session = drums["session_clips"]
        assert len(session) == 1
        assert session[0]["name"] == "Session Drums"
        assert session[0]["slot_index"] == 0

    def test_bass_arrangement_clips(self, structure):
        bass = next(t for t in structure["tracks"] if t["name"] == "Bass 808")
        assert len(bass["arrangement_clips"]) == 1
        assert bass["arrangement_clips"][0]["name"] == "Bass Line"
        assert bass["arrangement_clips"][0]["length"] == 32.0


# ===========================================================================
# Test: Device reading
# ===========================================================================


class TestStructureReadsDevices:
    def test_drums_has_device(self, structure):
        drums = next(t for t in structure["tracks"] if t["name"] == "Drums")
        assert len(drums["devices"]) == 1
        assert drums["devices"][0]["name"] == "Drum Rack"

    def test_bass_has_two_devices(self, structure):
        bass = next(t for t in structure["tracks"] if t["name"] == "Bass 808")
        assert len(bass["devices"]) == 2
        names = [d["name"] for d in bass["devices"]]
        assert "Serum" in names
        assert "EQ Eight" in names

    def test_device_type(self, structure):
        bass = next(t for t in structure["tracks"] if t["name"] == "Bass 808")
        serum = next(d for d in bass["devices"] if d["name"] == "Serum")
        assert serum["type"] == "PluginDevice"

    def test_return_track_device(self, structure):
        reverb_bus = next(t for t in structure["tracks"] if t["name"] == "Reverb Bus")
        assert len(reverb_bus["devices"]) == 1
        assert reverb_bus["devices"][0]["name"] == "Reverb"

    def test_master_track_device(self, structure):
        master = structure["master_track"]
        assert len(master["devices"]) == 1
        assert master["devices"][0]["name"] == "Limiter"

    def test_vocal_has_compressor(self, structure):
        vocal = next(t for t in structure["tracks"] if t["name"] == "Vocal")
        assert len(vocal["devices"]) == 1
        assert vocal["devices"][0]["name"] == "Compressor"


# ===========================================================================
# Test: Tempo and Time Signature
# ===========================================================================


class TestStructureTempo:
    def test_tempo(self, structure):
        """BPM matches project."""
        assert structure["tempo"] == 95.0

    def test_time_signature(self, structure):
        """Time signature is 4/4."""
        assert structure["time_signature"]["numerator"] == 4
        assert structure["time_signature"]["denominator"] == 4


# ===========================================================================
# Test: Edge cases
# ===========================================================================


class TestStructureEdgeCases:
    def test_empty_liveset(self, tmp_path):
        """Handle LiveSet with no tracks gracefully."""
        xml = b"""\
<?xml version="1.0" encoding="UTF-8"?>
<Ableton MajorVersion="5" MinorVersion="11.0.12" SchemaChangeCount="3" Creator="Ableton Live 11.0.12">
    <LiveSet>
        <Tracks/>
        <MasterTrack>
            <Name><EffectiveName Value="Master"/></Name>
            <DeviceChain>
                <Mixer>
                    <Tempo><Manual Value="120"/></Tempo>
                </Mixer>
            </DeviceChain>
        </MasterTrack>
    </LiveSet>
</Ableton>
"""
        path = tmp_path / "empty.als"
        with gzip.open(path, "wb") as f:
            f.write(xml)
        tree = als_read(path)
        s = als_get_structure(tree)
        assert len(s["tracks"]) == 0
        assert s["tempo"] == 120.0

    def test_no_liveset(self, tmp_path):
        """Handle missing LiveSet."""
        xml = b'<?xml version="1.0"?><Ableton MajorVersion="5"/>'
        path = tmp_path / "broken.als"
        with gzip.open(path, "wb") as f:
            f.write(xml)
        tree = als_read(path)
        s = als_get_structure(tree)
        assert "error" in s


# ===========================================================================
# Test: Real .als file
# ===========================================================================


class TestStructureRealFile:
    def test_real_file_tracks(self, real_als_tree):
        """Real .als has expected tracks."""
        s = als_get_structure(real_als_tree)
        assert len(s["tracks"]) == 11  # 7 midi + 2 audio + 2 return

    def test_real_file_tempo(self, real_als_tree):
        """Real .als tempo is 88 BPM."""
        s = als_get_structure(real_als_tree)
        assert s["tempo"] == 88.0

    def test_real_file_track_types(self, real_als_tree):
        """Real .als has midi, audio, and return tracks."""
        s = als_get_structure(real_als_tree)
        types = {t["type"] for t in s["tracks"]}
        assert "midi" in types
        assert "audio" in types
        assert "return" in types

    def test_real_file_cosmic_synth(self, real_als_tree):
        """Cosmic Synth track has devices."""
        s = als_get_structure(real_als_tree)
        synth = next(t for t in s["tracks"] if t["name"] == "Cosmic Synth")
        assert len(synth["devices"]) == 4

    def test_real_file_master_track(self, real_als_tree):
        """Real .als has master track."""
        s = als_get_structure(real_als_tree)
        assert s["master_track"] is not None
        assert s["master_track"]["name"] == "Master"
