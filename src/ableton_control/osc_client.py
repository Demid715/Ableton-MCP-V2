"""OSC client for communicating with AbletonOSC M4L device.

Uses python-osc (pythonosc) for UDP communication:
- Send OSC messages to Ableton on port 11000
- Receive responses on port 11001 via async UDP server
"""

import asyncio
from typing import Any

from pythonosc.dispatcher import Dispatcher
from pythonosc.osc_server import AsyncIOOSCUDPServer
from pythonosc.udp_client import SimpleUDPClient

from src.shared.config import AbletonOSCConfig
from src.shared.logger import get_logger

logger = get_logger(__name__)


class AbletonOSCClient:
    """Async OSC client for AbletonOSC communication.

    Sends OSC messages to AbletonOSC (M4L device) and receives responses
    via a local UDP listener. Supports request-response pattern with timeouts.
    """

    def __init__(self, config: AbletonOSCConfig | None = None) -> None:
        self._config = config or AbletonOSCConfig()
        self._client = SimpleUDPClient(self._config.host, self._config.send_port)
        self._dispatcher = Dispatcher()
        self._server: AsyncIOOSCUDPServer | None = None
        self._transport: asyncio.DatagramTransport | None = None
        self._pending: dict[str, asyncio.Future[list[Any]]] = {}
        self._started = False

        # Catch-all handler for responses
        self._dispatcher.set_default_handler(self._handle_response)

    def _handle_response(self, address: str, *args: Any) -> None:
        """Handle incoming OSC response from Ableton."""
        key = address
        if key in self._pending and not self._pending[key].done():
            self._pending[key].set_result(list(args))
        else:
            logger.debug("Unhandled OSC response: %s %s", address, args)

    async def start(self) -> None:
        """Start the OSC response listener on recv_port."""
        if self._started:
            return

        loop = asyncio.get_running_loop()
        self._server = AsyncIOOSCUDPServer(
            (self._config.host, self._config.recv_port),
            self._dispatcher,
            loop,  # type: ignore[arg-type]
        )
        transport, _ = await self._server.create_serve_endpoint()
        self._transport = transport  # type: ignore[assignment]
        self._started = True
        logger.info("OSC listener started on %s:%d", self._config.host, self._config.recv_port)

    async def stop(self) -> None:
        """Stop the OSC response listener."""
        if self._transport:
            self._transport.close()
            self._transport = None
        self._started = False
        # Cancel any pending futures
        for future in self._pending.values():
            if not future.done():
                future.cancel()
        self._pending.clear()
        logger.info("OSC listener stopped")

    def send(self, address: str, *args: Any) -> None:
        """Send an OSC message without waiting for response.

        Args:
            address: OSC address (e.g., "/live/song/start_playing").
            *args: Message arguments.
        """
        self._client.send_message(address, list(args) if args else [])
        logger.debug("OSC sent: %s %s", address, args)

    async def query(self, address: str, *args: Any, timeout: float | None = None) -> list[Any]:
        """Send an OSC message and wait for a response.

        AbletonOSC convention: send to /live/X/get/Y, response comes on /live/X/get/Y.

        Args:
            address: OSC address to query.
            *args: Message arguments.
            timeout: Response timeout in seconds. None uses config default.

        Returns:
            List of response values.

        Raises:
            TimeoutError: If no response within timeout.
            ConnectionError: If listener not started.
        """
        if not self._started:
            await self.start()

        timeout = timeout or self._config.timeout
        loop = asyncio.get_running_loop()
        future: asyncio.Future[list[Any]] = loop.create_future()

        self._pending[address] = future

        try:
            self.send(address, *args)
            result = await asyncio.wait_for(future, timeout=timeout)
            return result
        except asyncio.TimeoutError:
            raise TimeoutError(f"Ableton not responding to {address} (timeout={timeout}s)")
        finally:
            self._pending.pop(address, None)

    async def query_chunked(
        self, address: str, *args: Any, timeout: float | None = None,
    ) -> list[Any]:
        """Send an OSC message and collect a chunked response.

        Browser API protocol:
        1. First message: total count (int)
        2. Following messages: JSON array chunks (str)
        3. Final message: "__END__" marker (str)

        Returns:
            List of all collected chunks (parsed JSON items).

        Raises:
            TimeoutError: If no response within timeout.
        """
        if not self._started:
            await self.start()

        timeout = timeout or self._config.timeout
        # Use a longer timeout for chunked — browser traversal can be slow
        chunk_timeout = max(timeout, 10.0)

        loop = asyncio.get_running_loop()
        all_items: list[Any] = []
        total_count = -1

        # Temporarily replace the default handler to collect chunked responses
        collected: asyncio.Queue[tuple[str, list[Any]]] = asyncio.Queue()

        def chunked_handler(addr: str, *resp_args: Any) -> None:
            if addr == address:
                collected.put_nowait((addr, list(resp_args)))
            else:
                # Pass through to normal handler
                self._handle_response(addr, *resp_args)

        # Swap handler
        self._dispatcher.set_default_handler(chunked_handler)
        try:
            self.send(address, *args)

            deadline = loop.time() + chunk_timeout
            while True:
                remaining = deadline - loop.time()
                if remaining <= 0:
                    raise TimeoutError(
                        f"Chunked response timeout for {address} "
                        f"(collected {len(all_items)} items so far)"
                    )
                try:
                    _, resp = await asyncio.wait_for(
                        collected.get(), timeout=remaining,
                    )
                except asyncio.TimeoutError:
                    raise TimeoutError(
                        f"Chunked response timeout for {address} "
                        f"(collected {len(all_items)} items so far)"
                    )

                # First message is count
                if total_count == -1 and len(resp) == 1 and isinstance(resp[0], (int, float)):
                    total_count = int(resp[0])
                    continue

                # End marker
                if len(resp) == 1 and resp[0] == "__END__":
                    break

                # JSON chunk
                if len(resp) == 1 and isinstance(resp[0], str):
                    import json
                    try:
                        chunk = json.loads(resp[0])
                        if isinstance(chunk, list):
                            all_items.extend(chunk)
                        else:
                            all_items.append(chunk)
                    except json.JSONDecodeError:
                        logger.warning("Invalid JSON chunk on %s: %s", address, resp[0][:100])

            logger.info("Chunked response complete: %d items (expected %d)", len(all_items), total_count)
            return all_items
        finally:
            # Restore default handler
            self._dispatcher.set_default_handler(self._handle_response)

    async def is_connected(self) -> bool:
        """Check if Ableton is reachable by querying tempo.

        Returns:
            True if Ableton responds, False otherwise.
        """
        try:
            await self.query("/live/song/get/tempo", timeout=1.0)
            return True
        except (TimeoutError, OSError):
            return False

    async def __aenter__(self) -> "AbletonOSCClient":
        await self.start()
        return self

    async def __aexit__(self, *exc: Any) -> None:
        await self.stop()
