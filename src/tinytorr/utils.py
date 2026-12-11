import re


CORRECT_INT = re.compile(rb"0|-?[1-9][0-9]*")


def to_int(buffer: bytes):
    if not CORRECT_INT.fullmatch(buffer):
        raise ValueError("Integer is in wrong format.")
    return int(buffer)


def next_char(buffer: bytes):
    return chr(buffer[0])


