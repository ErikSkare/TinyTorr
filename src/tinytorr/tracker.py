import asyncio
import logging
from typing import Optional
from requests import Request, PreparedRequest, Session
from urllib.parse import quote_from_bytes
from .client import Client
from .peer import Peer
from .bencoding import decode


logger = logging.getLogger(__name__)


class Tracker:
    def __init__(self, client: Client, info_hash: bytes, announce_url: str, timeout: int = 5) -> None:
        if len(info_hash) != 20:
            raise ValueError("Length of info_hash must be exactly 20 bytes.")

        self._client = client
        self._info_hash = info_hash
        self._announce_url = announce_url
        self._timeout = timeout
        self._session = Session()
        self._tracker_id = None

    async def announce(
        self, 
        event: Optional[str], 
        downloaded: int, 
        uploaded: int, 
        left: int
    ) -> Optional[tuple[int, list[Peer]]]:
        request = self._assemble_request(event, downloaded, uploaded, left)

        try:
            response = await asyncio.to_thread(self._session.send, request, timeout=self._timeout)
            response.raise_for_status()
            response = decode(response.content)
        except Exception:
            logger.exception("Tracker error: Failed to reach %s.", self._announce_url)
            return None
        
        if response is None:
            logger.error("Tracker error: Failed to decode response from %s.", self._announce_url)
            return None
        
        if b'failure reason' in response:
            logger.error("Tracker error: %s responded with failure - %s.", self._announce_url, response[b'failure reason'])
            return None

        if b'warning message' in response:
            logger.warning("Tracker warning: %s responded with warning - %s.", self._announce_url, response[b'warning message'])
        
        self._tracker_id = response.get(b'tracker id', self._tracker_id)

        return self._extract(response)

    def close(self) -> None:
        self._session.close()

    def _assemble_request(
        self, 
        event: Optional[str], 
        downloaded: int, 
        uploaded: int, 
        left: int
    ) -> PreparedRequest:
        params = {
            "port": self._client.port,
            "downloaded": downloaded,
            "uploaded": uploaded,
            "left": left,
            "compact": 1,
            "no_peer_id": 1,
        }

        if self._tracker_id: params["trackerid"] = self._tracker_id
        if event: params["event"] = event

        request = Request("GET", self._announce_url, params=params)
        request = request.prepare()

        request.url += "&info_hash=" + quote_from_bytes(self._info_hash, safe="")
        request.url += "&peer_id=" + quote_from_bytes(self._client.peer_id, safe="")

        return request

    def _extract(self, response: dict) -> Optional[tuple[int, list[Peer]]]:
        if not isinstance(response, dict):
            logger.error("Tracker error: Unexpected response type.")
            return None

        if b'interval' not in response or b'peers' not in response:
            logger.error("Tracker error: Expected 'interval' and 'peers' keys to be present.")
            return None

        interval = max(response.get(b'min interval', 0), response.get(b'interval'))
        raw_peers, peers = response[b'peers'], []

        if isinstance(raw_peers, list):
            for entry in raw_peers:
                peers.append(Peer(entry[b'ip'].decode("ascii"), entry[b'port']))
        elif isinstance(raw_peers, bytes):
            if len(raw_peers) % 6 != 0:
                logger.error("Tracker error: Expected length of 'peers' to be divisible by 6.")
                return None

            for i in range(0, len(raw_peers), 6):
                ip = '.'.join(map(str, raw_peers[i:(i + 4)]))
                port = int.from_bytes(raw_peers[(i + 4):(i + 6)], 'big')
                peers.append(Peer(ip, port))
        else:
            logger.error("Tracker error: Expected type of 'peers' to be list or bytes.")
            return None

        return (interval, peers)


