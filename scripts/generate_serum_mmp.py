"""Generate comprehensive Serum AbletonMCP.mmp with all 92 discovered parameters."""

import json
import struct
from pathlib import Path

# All discovered Serum parameter positions (byte index in .mmp → parameter name)
# Collected via IndexTest.mmp methodology
PARAMS = {
    # OSC A
    1: "Osc_A_Level",
    2: "Osc_A_Pan",
    3: "Osc_A_Oct",
    4: "Osc_A_Semi",
    5: "Osc_A_Fine",
    7: "Osc_A_Detune",
    8: "Osc_A_Blend",
    10: "Osc_A_Coarse",
    11: "Osc_A_WT_Pos",
    12: "Osc_A_Rand",
    13: "Osc_A_Phase",
    # OSC B
    14: "Osc_B_Level",
    15: "Osc_B_Pan",
    16: "Osc_B_Oct",
    17: "Osc_B_Semi",
    18: "Osc_B_Fine",
    20: "Osc_B_Detune",
    21: "Osc_B_Blend",
    23: "Osc_B_Coarse",
    24: "Osc_B_WT_Pos",
    25: "Osc_B_Rand",
    26: "Osc_B_Phase",
    # Noise
    27: "Noise_Level",
    30: "Noise_Pan",
    31: "Noise_Rand",
    32: "Noise_Phase",
    # Sub
    33: "Sub_Level",
    34: "Sub_Pan",
    # Env 1
    35: "Env1_Attack",
    36: "Env1_Hold",
    37: "Env1_Decay",
    38: "Env1_Sustain",
    39: "Env1_Release",
    # Filter
    45: "Filter_Cutoff",
    46: "Filter_Resonance",
    47: "Filter_Drive",
    48: "Filter_Fat",
    49: "Filter_Mix",
    50: "Filter_Pan",
    # Env 2
    51: "Env2_Attack",
    52: "Env2_Hold",
    53: "Env2_Decay",
    54: "Env2_Sustain",
    55: "Env2_Release",
    # Env 3
    56: "Env3_Attack",
    57: "Env3_Hold",
    58: "Env3_Decay",
    59: "Env3_Sustain",
    60: "Env3_Release",
    # LFOs
    61: "LFO1_Rate",
    62: "LFO2_Rate",
    63: "LFO3_Rate",
    64: "LFO4_Rate",
    # FX — Reverb
    81: "Reverb_Mix",
    82: "Reverb_Size",
    83: "Reverb_PreDelay",
    84: "Reverb_LowCut",
    85: "Reverb_Damp",
    86: "Reverb_HighCut",
    87: "Reverb_Width",
    # FX — EQ
    88: "EQ_Low_Freq",
    89: "EQ_High_Freq",
    92: "EQ_Low_Gain",
    93: "EQ_High_Gain",
    # FX — Distortion
    96: "Distortion_Mix",
    97: "Distortion_Drive",
    # FX — Flanger
    103: "Flanger_Mix",
    105: "Flanger_Rate",
    106: "Flanger_Depth",
    107: "Flanger_Feedback",
    # FX — Phaser
    109: "Phaser_Mix",
    111: "Phaser_Rate",
    112: "Phaser_Depth",
    114: "Phaser_Feedback",
    # FX — Chorus
    116: "Chorus_Mix",
    118: "Chorus_Rate",
    119: "Chorus_Delay1",
    120: "Chorus_Delay2",
    121: "Chorus_Depth",
    122: "Chorus_Feed",
    123: "Chorus_LPF",
    # FX — Delay
    124: "Delay_Mix",
    132: "Delay_Feedback",
    # FX — Compressor
    135: "Compressor_Threshold",
    139: "Compressor_Gain",
    # FX — Filter FX
    141: "FilterFX_Mix",
    143: "FilterFX_Cutoff",
    144: "FilterFX_Resonance",
    # FX — Hyper
    147: "Hyper_Mix",
    148: "Hyper_Rate",
    # FX — Dimension
    152: "Dimension_Size",
    153: "Dimension_Mix",
}

# Blocked CCs (Ableton intercepts or reserved)
BLOCKED_CCS = {0, 1, 7, 10, 11, 32}

MMP_SIZE = 285
UNMAPPED = 0xFF


def assign_ccs(params: dict[int, str]) -> dict[int, int]:
    """Assign unique CC numbers to each position, avoiding blocked CCs."""
    position_to_cc: dict[int, int] = {}
    cc = 2  # Start from CC2
    for pos in sorted(params.keys()):
        while cc in BLOCKED_CCS:
            cc += 1
        if cc > 127:
            raise ValueError(f"Ran out of CC numbers at position {pos}")
        position_to_cc[pos] = cc
        cc += 1
    return position_to_cc


def generate_mmp(position_to_cc: dict[int, int], output_path: Path) -> None:
    """Generate .mmp binary file."""
    data = bytearray([UNMAPPED] * MMP_SIZE)
    for pos, cc in position_to_cc.items():
        if pos < MMP_SIZE:
            data[pos] = cc
    output_path.write_bytes(bytes(data))
    print(f"Generated {output_path} ({len(data)} bytes, {len(position_to_cc)} params mapped)")


def generate_cc_map_json(
    params: dict[int, str],
    position_to_cc: dict[int, int],
    output_path: Path,
) -> None:
    """Generate serum_cc_map.json with all parameters."""
    cc_map = {
        "plugin": "Serum",
        "params": {},
        "note": "92 parameters mapped. Avoid CC0,1,7,10,11,32 (Ableton intercepts/reserved).",
        "mmp_file": "AbletonMCP.mmp",
        "total_params": len(params),
        "blocked_ccs": sorted(BLOCKED_CCS),
    }

    for pos in sorted(params.keys()):
        name = params[pos]
        cc = position_to_cc[pos]
        cc_map["params"][name] = {
            "cc": cc,
            "position": pos,
        }

    output_path.write_text(json.dumps(cc_map, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Generated {output_path} ({len(params)} params)")


def main() -> None:
    project_root = Path(__file__).parent.parent

    # Assign CCs
    position_to_cc = assign_ccs(PARAMS)

    # Print mapping table
    print(f"\n{'Parameter':<25} {'Position':>8} {'CC':>4}")
    print("-" * 40)
    for pos in sorted(PARAMS.keys()):
        print(f"{PARAMS[pos]:<25} {pos:>8} {position_to_cc[pos]:>4}")

    # Generate .mmp
    mmp_path = project_root / "Serum Presets" / "System" / "MIDI CC Maps" / "AbletonMCP.mmp"
    mmp_path.parent.mkdir(parents=True, exist_ok=True)
    generate_mmp(position_to_cc, mmp_path)

    # Generate JSON
    json_path = project_root / "data" / "serum_cc_map.json"
    generate_cc_map_json(PARAMS, position_to_cc, json_path)

    # Summary
    print(f"\nTotal: {len(PARAMS)} parameters mapped")
    print(f"CC range: {min(position_to_cc.values())}-{max(position_to_cc.values())}")
    print(f"Blocked CCs: {sorted(BLOCKED_CCS)}")


if __name__ == "__main__":
    main()
