"""Tests for Task 16: MIDI CC Send & Program Change."""

from unittest.mock import MagicMock, call, patch

import pytest

from src.midi_bridge.cc_sender import (
    midi_bank_select,
    midi_cc_send,
    midi_cc_sweep,
    midi_program_change,
)
from src.midi_bridge.port_manager import MidiPortError


@pytest.fixture
def mock_port() -> MagicMock:
    """Connected MidiPortManager mock."""
    port = MagicMock()
    port.is_connected = True
    return port


# ===========================================================================
# Test: midi_cc_send
# ===========================================================================


class TestCCSend:
    def test_cc_send_valid(self, mock_port: MagicMock) -> None:
        """Sends correct MIDI CC message [0xBn, cc, value]."""
        midi_cc_send(mock_port, channel=0, cc=1, value=64)
        mock_port.send_message.assert_called_once_with([0xB0, 1, 64])

    def test_cc_send_channel_15(self, mock_port: MagicMock) -> None:
        """Channel 15 → status byte 0xBF."""
        midi_cc_send(mock_port, channel=15, cc=7, value=100)
        mock_port.send_message.assert_called_once_with([0xBF, 7, 100])

    def test_cc_send_range_clamp(self, mock_port: MagicMock) -> None:
        """Value > 127 clamped to 127."""
        midi_cc_send(mock_port, channel=0, cc=1, value=200)
        mock_port.send_message.assert_called_once_with([0xB0, 1, 127])

    def test_cc_send_negative_clamped(self, mock_port: MagicMock) -> None:
        """Negative value clamped to 0."""
        midi_cc_send(mock_port, channel=0, cc=1, value=-10)
        mock_port.send_message.assert_called_once_with([0xB0, 1, 0])

    def test_cc_send_channel_clamped(self, mock_port: MagicMock) -> None:
        """Channel > 15 clamped."""
        midi_cc_send(mock_port, channel=20, cc=1, value=64)
        # Channel 15 → 0xBF
        mock_port.send_message.assert_called_once_with([0xBF, 1, 64])

    def test_cc_send_not_connected(self) -> None:
        """Raises when port not connected."""
        port = MagicMock()
        port.is_connected = False
        port.send_message.side_effect = MidiPortError("Not connected")
        with pytest.raises(MidiPortError):
            midi_cc_send(port, 0, 1, 64)


# ===========================================================================
# Test: midi_program_change
# ===========================================================================


class TestProgramChange:
    def test_program_change(self, mock_port: MagicMock) -> None:
        """Sends [0xCn, program]."""
        midi_program_change(mock_port, channel=0, program=42)
        mock_port.send_message.assert_called_once_with([0xC0, 42])

    def test_program_change_channel_5(self, mock_port: MagicMock) -> None:
        """Channel 5 → status byte 0xC5."""
        midi_program_change(mock_port, channel=5, program=0)
        mock_port.send_message.assert_called_once_with([0xC5, 0])

    def test_program_change_clamped(self, mock_port: MagicMock) -> None:
        """Program > 127 clamped."""
        midi_program_change(mock_port, channel=0, program=200)
        mock_port.send_message.assert_called_once_with([0xC0, 127])


# ===========================================================================
# Test: midi_bank_select
# ===========================================================================


class TestBankSelect:
    def test_bank_select(self, mock_port: MagicMock) -> None:
        """Sends CC0 + CC32 + PC sequence."""
        midi_bank_select(mock_port, channel=0, msb=1, lsb=2, program=10)

        calls = mock_port.send_message.call_args_list
        assert len(calls) == 3
        # CC0 (Bank MSB)
        assert calls[0] == call([0xB0, 0, 1])
        # CC32 (Bank LSB)
        assert calls[1] == call([0xB0, 32, 2])
        # Program Change
        assert calls[2] == call([0xC0, 10])

    def test_bank_select_channel_9(self, mock_port: MagicMock) -> None:
        """Bank select on channel 9 (drums)."""
        midi_bank_select(mock_port, channel=9, msb=0, lsb=0, program=0)

        calls = mock_port.send_message.call_args_list
        assert calls[0] == call([0xB9, 0, 0])
        assert calls[1] == call([0xB9, 32, 0])
        assert calls[2] == call([0xC9, 0])


# ===========================================================================
# Test: midi_cc_sweep
# ===========================================================================


class TestCCSweep:
    @patch("src.midi_bridge.cc_sender.time.sleep")
    def test_cc_sweep_smooth(self, mock_sleep: MagicMock, mock_port: MagicMock) -> None:
        """N steps with correct timing."""
        midi_cc_sweep(mock_port, channel=0, cc=1, start=0, end=127, duration_ms=100, steps=4)

        # steps+1 = 5 messages sent
        assert mock_port.send_message.call_count == 5

        # Check values: 0, 32, 64, 95, 127 (rounded)
        sent_values = [c.args[0][2] for c in mock_port.send_message.call_args_list]
        assert sent_values[0] == 0
        assert sent_values[-1] == 127

        # 4 sleep calls (between steps, not after last)
        assert mock_sleep.call_count == 4
        # Each sleep ≈ 0.025s (100ms / 4 steps)
        mock_sleep.assert_called_with(pytest.approx(0.025, abs=0.001))

    @patch("src.midi_bridge.cc_sender.time.sleep")
    def test_cc_sweep_decreasing(self, mock_sleep: MagicMock, mock_port: MagicMock) -> None:
        """Sweep from high to low."""
        midi_cc_sweep(mock_port, channel=0, cc=1, start=127, end=0, duration_ms=50, steps=2)

        sent_values = [c.args[0][2] for c in mock_port.send_message.call_args_list]
        assert sent_values[0] == 127
        assert sent_values[-1] == 0

    def test_cc_sweep_invalid_steps(self, mock_port: MagicMock) -> None:
        """Steps < 1 raises ValueError."""
        with pytest.raises(ValueError, match="steps"):
            midi_cc_sweep(mock_port, 0, 1, 0, 127, 100, steps=0)

    def test_cc_sweep_invalid_duration(self, mock_port: MagicMock) -> None:
        """duration_ms < 1 raises ValueError."""
        with pytest.raises(ValueError, match="duration_ms"):
            midi_cc_sweep(mock_port, 0, 1, 0, 127, duration_ms=0)

    @patch("src.midi_bridge.cc_sender.time.sleep")
    def test_cc_sweep_single_step(self, mock_sleep: MagicMock, mock_port: MagicMock) -> None:
        """Single step sweep sends start and end."""
        midi_cc_sweep(mock_port, channel=0, cc=1, start=0, end=100, duration_ms=10, steps=1)

        assert mock_port.send_message.call_count == 2
        sent_values = [c.args[0][2] for c in mock_port.send_message.call_args_list]
        assert sent_values == [0, 100]
