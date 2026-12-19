import re


CORRECT_INT = re.compile(rb"0|-?[1-9][0-9]*")


def to_int(buffer: bytes):
    if not CORRECT_INT.fullmatch(buffer):
        raise ValueError("Integer is in wrong format.")
    return int(buffer)


def next_char(buffer: bytes):
    return chr(buffer[0])


def handshake_payload(info_hash: bytes, peer_id: bytes) -> bytearray:

    payload = bytearray(68)

    payload[:1] = (19).to_bytes(1, byteorder="big")
    payload[1:20] = b"BitTorrent protocol"
    payload[28:48] = info_hash
    payload[48:68] = peer_id

    return payload


