"""MIDI Port Manager — connect to loopMIDI virtual ports via python-rtmidi.

Provides list/connect/disconnect for MIDI output ports.
Designed for loopMIDI virtual port "AbletonMCP" on Windows.
"""

from typing import Any

import rtmidi

from src.shared.logger import get_logger

logger = get_logger(__name__)


class MidiPortError(Exception):
    """Error during MIDI port operations."""


def _get_port_names() -> list[str]:
    """Get list of available MIDI output port names."""
    tmp = rtmidi.MidiOut()
    ports: list[str] = tmp.get_ports()
    del tmp
    return ports


class MidiPortManager:
    """Manages a single MIDI output connection via python-rtmidi."""

    def __init__(self) -> None:
        self._midi_out: rtmidi.MidiOut | None = None
        self._connected_port: str | None = None

    @property
    def is_connected(self) -> bool:
        """Whether a port is currently open."""
        return self._midi_out is not None and self._midi_out.is_port_open()

    @property
    def connected_port(self) -> str | None:
        """Name of the currently connected port."""
        return self._connected_port if self.is_connected else None

    def list_ports(self) -> list[dict[str, Any]]:
        """List available MIDI output ports.

        Returns:
            List of {"index": int, "name": str} dicts.
        """
        ports = _get_port_names()
        return [{"index": i, "name": name} for i, name in enumerate(ports)]

    def connect(self, port_name: str) -> None:
        """Connect to a MIDI output port by name (partial match).

        Args:
            port_name: Full or partial port name (e.g. "AbletonMCP", "loopMIDI").

        Raises:
            MidiPortError: If port not found or connection fails.
        """
        if self.is_connected:
            self.disconnect()

        ports = _get_port_names()
        if not ports:
            raise MidiPortError(
                "No MIDI output ports available. Is loopMIDI running?"
            )

        # Find port by partial name match (case-insensitive)
        target_lower = port_name.lower()
        matched_index: int | None = None
        matched_name: str | None = None

        for i, name in enumerate(ports):
            if target_lower in name.lower():
                matched_index = i
                matched_name = name
                break

        if matched_index is None or matched_name is None:
            available = ", ".join(ports)
            raise MidiPortError(
                f"Port '{port_name}' not found. Available: {available}"
            )

        self._do_open(matched_index, matched_name)

    def connect_by_index(self, index: int) -> None:
        """Connect to a MIDI output port by index.

        Args:
            index: Port index from list_ports().

        Raises:
            MidiPortError: If index out of range or connection fails.
        """
        if self.is_connected:
            self.disconnect()

        ports = _get_port_names()
        if index < 0 or index >= len(ports):
            raise MidiPortError(
                f"Port index {index} out of range (0-{len(ports) - 1})"
            )

        self._do_open(index, ports[index])

    def _do_open(self, index: int, port_name: str) -> None:
        """Open a port by index and store the connection."""
        midi_out = rtmidi.MidiOut()
        try:
            midi_out.open_port(index)
        except Exception as e:
            raise MidiPortError(f"Failed to open port '{port_name}': {e}") from e

        self._midi_out = midi_out
        self._connected_port = port_name
        logger.info("Connected to MIDI port: %s (index %d)", port_name, index)

    def disconnect(self) -> None:
        """Close the current MIDI port connection."""
        if self._midi_out is not None:
            port_name = self._connected_port
            try:
                if self._midi_out.is_port_open():
                    self._midi_out.close_port()
            except Exception:
                pass
            self._midi_out = None
            self._connected_port = None
            logger.info("Disconnected from MIDI port: %s", port_name)

    def send_message(self, message: list[int]) -> None:
        """Send a raw MIDI message.

        Args:
            message: MIDI message bytes (e.g. [0xB0, 1, 64] for CC).

        Raises:
            MidiPortError: If not connected.
        """
        if not self.is_connected:
            raise MidiPortError("Not connected to any MIDI port")
        self._midi_out.send_message(message)  # type: ignore[union-attr]

    def __del__(self) -> None:
        """Clean up on garbage collection."""
        self.disconnect()
