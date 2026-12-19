import asyncio
from typing import Optional
from collections.abc import Callable
from .client import Client
from .storage import StoragePool
from .utils import handshake_payload


class Peer:
    def __init__(self,
        client: Client,
        pool: StoragePool
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter, 
        callback: Callable[["Peer"], None],
        info_hash: Optional[bytes] = None
    ) -> None:
        if info_hash and not pool.contains(info_hash):
            raise ValueError("Storage pool must contain provided info hash.")

        self._client = client
        self._pool = pool
        self._reader = reader
        self._writer = writer
        self._callback = callback
        self._info_hash = info_hash

    async def handshake(self) -> bool:
        async def send_payload():
            payload = handshake_payload(self._info_hash, self._client.peer_id)

            self._writer.write(payload)
            await self._writer.drain()

        async def receive_hash():
            length = await self._reader.readexactly(1)
            length = int.from_bytes(length, "big")

            received = await self._reader.readexactly(29 + length)

            hash_offset = 9 + length
            return received[hash_offset]

        if self._info_hash: 
            await send_payload()

        info_hash = await receive_hash()

        if not self._info_hash:
            if self._pool.contains(info_hash)
                self._info_hash = info_hash
                await send_payload() 
                self._peer_id = await self._reader.readexactly(20)
                return True
            else:
                return False
        else:
            self._peer_id = await self._reader.readexactly(20)
            return info_hash == self._info_hash

    async def listen(self) -> None:
        def loop():
            try:
                while True:
                    length = self._reader.readexactly(4)
                    length = int.from_bytes(length, "big")

                    payload = self._reader.readexactly(length)
                    self._handle(payload)
            except asyncio.CancelledError:
                pass

        self._task = asyncio.create_task(loop)

    async def close(self) -> None:
        if self._task:
            self._task.close()
            await asyncio.gather(self._task)
            self._task = None
        
        if self._writer:
            self._writer.close()
            await self._writer.wait_closed()
            self._writer = None

        self._callback(self)

    def _handle(self, payload: bytes) -> None:
        pass
