"""MIDI CC Send & Program Change — send CC, PC, bank select, and sweep messages.

All functions operate on a connected MidiPortManager instance.
"""

import time

from src.midi_bridge.port_manager import MidiPortManager
from src.shared.logger import get_logger

logger = get_logger(__name__)


def _clamp(value: int, lo: int, hi: int) -> int:
    """Clamp integer to [lo, hi]."""
    return max(lo, min(hi, value))


def midi_cc_send(
    port: MidiPortManager,
    channel: int,
    cc: int,
    value: int,
) -> None:
    """Send a MIDI Control Change message.

    Args:
        port: Connected MidiPortManager.
        channel: MIDI channel (0-15).
        cc: CC number (0-127).
        value: CC value (0-127, clamped).

    Raises:
        MidiPortError: If not connected.
    """
    ch = _clamp(channel, 0, 15)
    cc_num = _clamp(cc, 0, 127)
    val = _clamp(value, 0, 127)

    message = [0xB0 | ch, cc_num, val]
    port.send_message(message)
    logger.debug("CC: ch=%d cc=%d val=%d", ch, cc_num, val)


def midi_program_change(
    port: MidiPortManager,
    channel: int,
    program: int,
) -> None:
    """Send a MIDI Program Change message.

    Args:
        port: Connected MidiPortManager.
        channel: MIDI channel (0-15).
        program: Program number (0-127, clamped).
    """
    ch = _clamp(channel, 0, 15)
    prog = _clamp(program, 0, 127)

    message = [0xC0 | ch, prog]
    port.send_message(message)
    logger.debug("PC: ch=%d prog=%d", ch, prog)


def midi_bank_select(
    port: MidiPortManager,
    channel: int,
    msb: int,
    lsb: int,
    program: int,
) -> None:
    """Send Bank Select (CC0 + CC32) followed by Program Change.

    Args:
        port: Connected MidiPortManager.
        channel: MIDI channel (0-15).
        msb: Bank Select MSB (CC0, 0-127).
        lsb: Bank Select LSB (CC32, 0-127).
        program: Program number (0-127).
    """
    midi_cc_send(port, channel, 0, msb)    # CC0 = Bank Select MSB
    midi_cc_send(port, channel, 32, lsb)   # CC32 = Bank Select LSB
    midi_program_change(port, channel, program)
    logger.debug("Bank Select: ch=%d msb=%d lsb=%d prog=%d", channel, msb, lsb, program)


def midi_cc_sweep(
    port: MidiPortManager,
    channel: int,
    cc: int,
    start: int,
    end: int,
    duration_ms: int,
    steps: int = 32,
) -> None:
    """Smoothly sweep a CC value from start to end over duration.

    Args:
        port: Connected MidiPortManager.
        channel: MIDI channel (0-15).
        cc: CC number (0-127).
        start: Starting CC value (0-127).
        end: Ending CC value (0-127).
        duration_ms: Total sweep duration in milliseconds.
        steps: Number of intermediate steps (default 32).

    Raises:
        MidiPortError: If not connected.
        ValueError: If steps < 1 or duration_ms < 1.
    """
    if steps < 1:
        raise ValueError("steps must be >= 1")
    if duration_ms < 1:
        raise ValueError("duration_ms must be >= 1")

    start_val = _clamp(start, 0, 127)
    end_val = _clamp(end, 0, 127)
    step_delay = duration_ms / 1000.0 / steps

    for i in range(steps + 1):
        t = i / steps
        value = int(start_val + (end_val - start_val) * t + 0.5)
        midi_cc_send(port, channel, cc, value)
        if i < steps:
            time.sleep(step_delay)

    logger.info(
        "CC sweep: ch=%d cc=%d %d→%d in %dms (%d steps)",
        channel, cc, start_val, end_val, duration_ms, steps,
    )
