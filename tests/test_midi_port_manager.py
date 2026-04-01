"""Tests for Task 15: MIDI Port Manager."""

from unittest.mock import MagicMock, patch

import pytest

from src.midi_bridge.port_manager import MidiPortError, MidiPortManager

# ===========================================================================
# Unit tests (mocked rtmidi)
# ===========================================================================


class TestListPorts:
    @patch("src.midi_bridge.port_manager.rtmidi")
    def test_list_midi_ports(self, mock_rtmidi: MagicMock) -> None:
        """Returns non-empty port list."""
        mock_out = MagicMock()
        mock_out.get_ports.return_value = [
            "loopMIDI Port 0",
            "AbletonMCP 1",
            "Microsoft GS Wavetable Synth 2",
        ]
        mock_rtmidi.MidiOut.return_value = mock_out

        pm = MidiPortManager()
        ports = pm.list_ports()

        assert len(ports) == 3
        assert ports[0]["name"] == "loopMIDI Port 0"
        assert ports[1]["index"] == 1

    @patch("src.midi_bridge.port_manager.rtmidi")
    def test_list_empty(self, mock_rtmidi: MagicMock) -> None:
        """Returns empty list when no ports."""
        mock_out = MagicMock()
        mock_out.get_ports.return_value = []
        mock_rtmidi.MidiOut.return_value = mock_out

        pm = MidiPortManager()
        assert pm.list_ports() == []


class TestConnect:
    @patch("src.midi_bridge.port_manager.rtmidi")
    def test_connect_to_port(self, mock_rtmidi: MagicMock) -> None:
        """Connects to port by partial name match."""
        mock_out = MagicMock()
        mock_out.get_ports.return_value = [
            "Microsoft GS Wavetable Synth 0",
            "AbletonMCP 1",
        ]
        mock_out.is_port_open.return_value = True
        mock_rtmidi.MidiOut.return_value = mock_out

        pm = MidiPortManager()
        pm.connect("AbletonMCP")

        mock_out.open_port.assert_called_once_with(1)
        assert pm.is_connected is True
        assert pm.connected_port == "AbletonMCP 1"

    @patch("src.midi_bridge.port_manager.rtmidi")
    def test_connect_case_insensitive(self, mock_rtmidi: MagicMock) -> None:
        """Case-insensitive port matching."""
        mock_out = MagicMock()
        mock_out.get_ports.return_value = ["AbletonMCP 0"]
        mock_out.is_port_open.return_value = True
        mock_rtmidi.MidiOut.return_value = mock_out

        pm = MidiPortManager()
        pm.connect("abletonmcp")
        mock_out.open_port.assert_called_once_with(0)

    @patch("src.midi_bridge.port_manager.rtmidi")
    def test_connect_nonexistent_port(self, mock_rtmidi: MagicMock) -> None:
        """Raises MidiPortError for unknown port."""
        mock_out = MagicMock()
        mock_out.get_ports.return_value = ["Microsoft GS Wavetable Synth 0"]
        mock_rtmidi.MidiOut.return_value = mock_out

        pm = MidiPortManager()
        with pytest.raises(MidiPortError, match="not found"):
            pm.connect("AbletonMCP")

    @patch("src.midi_bridge.port_manager.rtmidi")
    def test_connect_no_ports(self, mock_rtmidi: MagicMock) -> None:
        """Raises MidiPortError when no ports available."""
        mock_out = MagicMock()
        mock_out.get_ports.return_value = []
        mock_rtmidi.MidiOut.return_value = mock_out

        pm = MidiPortManager()
        with pytest.raises(MidiPortError, match="No MIDI output ports"):
            pm.connect("AbletonMCP")

    @patch("src.midi_bridge.port_manager.rtmidi")
    def test_connect_by_index(self, mock_rtmidi: MagicMock) -> None:
        """Connects by port index."""
        mock_out = MagicMock()
        mock_out.get_ports.return_value = ["Port A 0", "Port B 1"]
        mock_out.is_port_open.return_value = True
        mock_rtmidi.MidiOut.return_value = mock_out

        pm = MidiPortManager()
        pm.connect_by_index(1)
        mock_out.open_port.assert_called_once_with(1)
        assert pm.connected_port == "Port B 1"

    @patch("src.midi_bridge.port_manager.rtmidi")
    def test_connect_by_index_out_of_range(self, mock_rtmidi: MagicMock) -> None:
        """Invalid index raises error."""
        mock_out = MagicMock()
        mock_out.get_ports.return_value = ["Port A 0"]
        mock_rtmidi.MidiOut.return_value = mock_out

        pm = MidiPortManager()
        with pytest.raises(MidiPortError, match="out of range"):
            pm.connect_by_index(5)


class TestDisconnect:
    @patch("src.midi_bridge.port_manager.rtmidi")
    def test_disconnect(self, mock_rtmidi: MagicMock) -> None:
        """Port closes cleanly."""
        mock_out = MagicMock()
        mock_out.get_ports.return_value = ["AbletonMCP 0"]
        mock_out.is_port_open.return_value = True
        mock_rtmidi.MidiOut.return_value = mock_out

        pm = MidiPortManager()
        pm.connect("AbletonMCP")
        pm.disconnect()

        mock_out.close_port.assert_called_once()
        assert pm.is_connected is False
        assert pm.connected_port is None

    def test_disconnect_without_connect(self) -> None:
        """Disconnect on unconnected is no-op."""
        pm = MidiPortManager()
        pm.disconnect()  # Should not raise
        assert pm.is_connected is False


class TestSendMessage:
    @patch("src.midi_bridge.port_manager.rtmidi")
    def test_send_message(self, mock_rtmidi: MagicMock) -> None:
        """Sends raw MIDI message."""
        mock_out = MagicMock()
        mock_out.get_ports.return_value = ["AbletonMCP 0"]
        mock_out.is_port_open.return_value = True
        mock_rtmidi.MidiOut.return_value = mock_out

        pm = MidiPortManager()
        pm.connect("AbletonMCP")
        pm.send_message([0xB0, 1, 64])

        mock_out.send_message.assert_called_once_with([0xB0, 1, 64])

    def test_send_without_connect(self) -> None:
        """Sending without connection raises error."""
        pm = MidiPortManager()
        with pytest.raises(MidiPortError, match="Not connected"):
            pm.send_message([0xB0, 1, 64])


# ===========================================================================
# Integration tests (real rtmidi, hardware-dependent)
# ===========================================================================


class TestRealPorts:
    def test_real_list_ports(self) -> None:
        """Real port listing works (may be empty on CI)."""
        pm = MidiPortManager()
        ports = pm.list_ports()
        # Should at least return a list (may be empty)
        assert isinstance(ports, list)
        if ports:
            assert "name" in ports[0]
            assert "index" in ports[0]

    def test_real_connect_nonexistent(self) -> None:
        """Graceful error for non-existent port on real system."""
        pm = MidiPortManager()
        ports = pm.list_ports()
        if not ports:
            pytest.skip("No MIDI ports available")
        with pytest.raises(MidiPortError, match="not found"):
            pm.connect("NonExistentPort12345")
