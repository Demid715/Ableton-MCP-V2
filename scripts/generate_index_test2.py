"""Generate IndexTest2.mmp — maps positions 128-255 to CC 0-127.

When loaded in Serum, right-clicking a knob shows "MIDI Learn: cc XX"
where the real position = XX + 128.
"""

from pathlib import Path

MMP_SIZE = 285
UNMAPPED = 0xFF


def main() -> None:
    project_root = Path(__file__).parent.parent
    output_path = project_root / "Serum Presets" / "System" / "MIDI CC Maps" / "IndexTest2.mmp"

    data = bytearray([UNMAPPED] * MMP_SIZE)

    # Positions 128-255 → CC 0-127
    for i in range(128):
        pos = 128 + i
        if pos < MMP_SIZE:
            data[pos] = i

    output_path.write_bytes(bytes(data))
    mapped = sum(1 for i in range(128, min(256, MMP_SIZE)) if data[i] != UNMAPPED)
    print(f"Generated {output_path} ({MMP_SIZE} bytes)")
    print(f"Mapped positions 128-{min(255, MMP_SIZE-1)} -> CC 0-{min(127, MMP_SIZE-129)}")
    print(f"Formula: real_position = shown_CC + 128")
    print(f"{mapped} positions mapped")


if __name__ == "__main__":
    main()
