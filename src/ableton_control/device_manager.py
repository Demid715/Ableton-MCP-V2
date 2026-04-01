"""Device (plugin) management on tracks."""

import json
from typing import Any

from src.ableton_control.osc_client import AbletonOSCClient
from src.shared.logger import get_logger

logger = get_logger(__name__)


class DeviceManager:
    """Manage devices (plugins/effects) on Ableton tracks via OSC."""

    def __init__(self, osc: AbletonOSCClient) -> None:
        self._osc = osc

    async def list_track_devices(self, track_id: int) -> list[dict[str, Any]]:
        """List all devices on a track.

        Args:
            track_id: Track index.

        Returns:
            List of dicts: {id, name}
        """
        num_resp = await self._osc.query("/live/track/get/num_devices", track_id)
        num_devices = int(num_resp[0])

        devices = []
        for i in range(num_devices):
            try:
                name_resp = await self._osc.query("/live/device/get/name", track_id, i)
                # Response format: [track_id, device_id, name]
                name = str(name_resp[-1]) if name_resp else f"Device {i}"
            except TimeoutError:
                logger.warning("Timeout getting name for device %d on track %d", i, track_id)
                name = f"Device {i} (timeout)"
            devices.append({
                "id": i,
                "name": name,
            })

        return devices

    async def get_device_parameters(self, track_id: int, device_id: int) -> list[dict[str, Any]]:
        """Get all parameters of a device.

        Args:
            track_id: Track index.
            device_id: Device index on the track.

        Returns:
            List of dicts: {id, name, value, min, max}
        """
        names_resp = await self._osc.query("/live/device/get/parameters/name", track_id, device_id)
        values_resp = await self._osc.query("/live/device/get/parameters/value", track_id, device_id)

        params = []
        names = names_resp if names_resp else []
        values = values_resp if values_resp else []

        for idx in range(len(names)):
            params.append({
                "id": idx,
                "name": str(names[idx]),
                "value": float(values[idx]) if idx < len(values) else 0.0,
                "min": 0.0,
                "max": 1.0,
            })

        return params

    async def set_device_parameter(self, track_id: int, device_id: int, param_id: int, value: float) -> None:
        """Set a single device parameter value.

        Args:
            track_id: Track index.
            device_id: Device index.
            param_id: Parameter index.
            value: Value in native parameter range (use get_parameters_full to see min/max).
        """
        self._osc.send("/live/device/set/parameter/value", track_id, device_id, param_id, value)
        logger.debug("Set param %d on device %d/%d to %.3f", param_id, track_id, device_id, value)

    async def add_device(self, track_id: int, device_uri: str) -> None:
        """Add a native Ableton device to a track.

        Args:
            track_id: Track index.
            device_uri: Ableton browser URI (e.g., "Audio Effects/EQ Eight").
        """
        self._osc.send("/live/track/add_device", track_id, device_uri)
        logger.info("Added device '%s' to track %d", device_uri, track_id)

    async def remove_device(self, track_id: int, device_id: int) -> None:
        """Remove a device from a track.

        Args:
            track_id: Track index.
            device_id: Device index.
        """
        self._osc.send("/live/track/delete_device", track_id, device_id)
        logger.info("Removed device %d from track %d", device_id, track_id)

    async def enable_device(self, track_id: int, device_id: int) -> None:
        """Enable a device."""
        self._osc.send("/live/device/set/is_enabled", track_id, device_id, 1)

    async def disable_device(self, track_id: int, device_id: int) -> None:
        """Disable a device."""
        self._osc.send("/live/device/set/is_enabled", track_id, device_id, 0)

    async def get_parameters_full(self, track_id: int, device_id: int) -> dict[str, Any]:
        """Get full parameter dump of a device as JSON.

        Returns comprehensive info: device_name, class_name, param_count,
        and list of parameters with id, name, value, min, max, default,
        is_quantized, value_string.

        Args:
            track_id: Track index.
            device_id: Device index.

        Returns:
            Dict with full device parameter info.
        """
        result = await self._osc.query(
            "/live/device/get/parameters/full", track_id, device_id, timeout=5.0,
        )
        if result and isinstance(result[0], str):
            parsed = json.loads(result[0])
            if isinstance(parsed, dict):
                if "error" in parsed:
                    raise RuntimeError(parsed["error"])
                return parsed
        return {"error": "unexpected response"}

    async def get_configure_list(self, track_id: int, device_id: int) -> dict[str, Any]:
        """Get Configure mode parameters for a device.

        For native devices: all parameters are returned.
        For VST/AU: only parameters added to Configure mode.

        Args:
            track_id: Track index.
            device_id: Device index.

        Returns:
            Dict with configure info including is_plugin flag.
        """
        result = await self._osc.query(
            "/live/device/get/configure/list", track_id, device_id, timeout=5.0,
        )
        if result and isinstance(result[0], str):
            parsed = json.loads(result[0])
            if isinstance(parsed, dict):
                if "error" in parsed:
                    raise RuntimeError(parsed["error"])
                return parsed
        return {"error": "unexpected response"}
