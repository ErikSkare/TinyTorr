from .utils import to_int, next_char


def encode(buffer: any):
    if isinstance(buffer, bytes):
        return _encode_bytes(buffer)
    elif isinstance(buffer, int):
        return _encode_int(buffer)
    elif isinstance(buffer, list):
        return _encode_list(buffer)
    elif isinstance(buffer, dict):
        return _encode_dict(buffer)
    else:
        raise ValueError("Wrong type provided.")


def decode(buffer: bytes):
    try:
        result, suffix = _decode(buffer)
    except Exception:
        return None

    if len(suffix) > 0:
        raise ValueError("Multiple objects present.")

    return result


def _decode(buffer: bytes):
    if next_char(buffer).isdigit():
        return _decode_bytes(buffer)
    elif next_char(buffer) == "i":
        return _decode_int(buffer)
    elif next_char(buffer) == "l":
        return _decode_list(buffer)
    elif next_char(buffer) == "d":
        return _decode_dict(buffer)


def _encode_bytes(buffer: bytes):
    result = f"{len(buffer)}:".encode("ascii")
    return result + buffer


def _encode_int(buffer: int):
    result = f"i{buffer}e".encode("ascii")
    return result


def _encode_list(buffer: list):
    result = b"l"
    for elem in buffer:
        result += encode(elem)
    result += b"e"
    return result


def _encode_dict(buffer: dict):
    result = b"d"
    for key, value in sorted(buffer.items()):
        if not isinstance(key, bytes):
            raise ValueError("Key must be string.")
        result += encode(key)
        result += encode(value)
    result += b"e"
    return result


def _decode_bytes(buffer: bytes):
    pos = buffer.find(b':')
    length = to_int(buffer[:pos])

    start, end = (pos + 1), (pos + 1 + length)
    
    if end > len(buffer):
        raise ValueError("Length is too large.")

    return buffer[start:end], buffer[end:]


def _decode_int(buffer: bytes):
    pos = buffer.find(b'e')
    return to_int(buffer[1:pos]), buffer[(pos + 1):]


def _decode_list(buffer: bytes):
    result = []
    suffix = buffer[1:]

    while next_char(suffix) != "e":
        value, suffix = _decode(suffix)
        result.append(value)

    return result, suffix[1:]


def _decode_dict(buffer: bytes):
    result = {}
    suffix = buffer[1:]

    while next_char(suffix) != "e":
        key, suffix = _decode(suffix) 
        value, suffix = _decode(suffix)
        
        if not isinstance(key, bytes):
            raise ValueError("Dict key must be string.")

        if key in result:
            raise ValueError("Dict contains duplicated key.")
        
        result[key] = value

    if list(result) != sorted(result): raise ValueError
    return result, suffix[1:]


