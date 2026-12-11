import os
import hashlib
from typing import Optional, BinaryIO
from dataclasses import dataclass


class Content:
    """
    Files associated with a torrent.

    :param base_path: The path to store the files into.
    :param piece_length: Length of a torrent piece in bytes.
    :param pieces: List of pieces containing hashes and acquired states.
    :param files: List of files containing paths relative to base and lengths in bytes. 
    """

    @dataclass
    class Piece:
        digest: bytes
        acquired: bool = False

    @dataclass
    class File:
        relative_path: str
        length: int

    def __init__(self, base_path: str, piece_length: int, pieces: list[Piece], files: list[File]) -> None:
        base_path = os.path.expanduser(base_path) 

        self._piece_length = piece_length
        self._pieces = pieces
        self._handles = self._initialize_handles(base_path, files)
        self._boundaries = self._initialize_boundaries(files)
        
    @property
    def bitfield(self) -> list[bool]:
        """
        Requests the bitfield representing the acquired pieces.

        :returns: A boolean for each piece, true if the piece has been acquired.
        """
        return [piece.acquired for piece in self._pieces]

    def put(self, piece_id: int, buffer: bytes) -> None:
        """
        Associates a piece with a buffer. Stores the buffer in all necessary files.

        :param piece_id: ID of the received piece.
        :param buffer: Data received for the piece.
        """
        if piece_id < 0 or piece_id >= len(self._pieces):
            raise ValueError("Unexpected piece ID.")

        if len(buffer) != self._get_expected_length(piece_id):
            raise ValueError("Invalid piece length.")

        if hashlib.sha1(buffer).digest() != self._pieces[piece_id].digest:
            raise ValueError("Piece digest does not match.")

        for file_id, file_handle in enumerate(self._handles):
            intersection = self._get_intersection(file_id, piece_id)

            if not intersection: 
                continue

            file_offset, piece_offset, intersection_length = intersection

            file_handle.seek(file_offset)
            file_handle.write(buffer[piece_offset:(piece_offset + intersection_length)])

        self._pieces[piece_id].acquired = True

    def retrieve(self, piece_id: int) -> bytes:
        """
        Queries a piece from content. Reads bytes from all the necessary files.
        
        :param piece_id: ID of the requested piece. 

        :returns: Buffer containing the requested piece data.
        """

        if piece_id < 0 or piece_id >= len(self._pieces):
            raise ValueError("Unexpected piece ID.")

        if not self._pieces[piece_id].acquired:
            raise ValueError("Piece has not been acquired yet.")

        buffer = bytearray(self._get_expected_length(piece_id))

        for file_id, file_handle in enumerate(self._handles):
            intersection = self._get_intersection(file_id, piece_id)

            if not intersection: 
                continue

            file_offset, piece_offset, intersection_length = intersection

            file_handle.seek(file_offset)
            data = file_handle.read(intersection_length)

            if len(data) != intersection_length:
                raise ValueError("Unexpected number of bytes read.")

            buffer[piece_offset:(piece_offset + intersection_length)] = data

        if hashlib.sha1(buffer).digest() != self._pieces[piece_id].digest:
            raise ValueError("Piece digest does not match.")

        return bytes(buffer)

    def close(self) -> None:
        """
        Closes all the file handles that have been opened.
        """

        for handle in self._handles:
            handle.close()

    def _initialize_handles(self, base_path: str, files: list[File]) -> list[BinaryIO]:
        handles = []

        for file in files:
            path = os.path.join(base_path, file.relative_path)
            os.makedirs(os.path.dirname(path) or '.', exist_ok=True)

            if os.path.isfile(path): 
                handles.append(open(path, "rb+"))
            else: 
                handles.append(open(path, "wb+"))

        return handles

    def _initialize_boundaries(self, files: list[File]) -> list[int]:
        boundaries = [0]

        for file in files:
            current = boundaries[-1] + file.length
            boundaries.append(current)

        return boundaries

    def _get_intersection(self, file_id: int, piece_id: int) -> Optional[tuple[int, int, int]]:
        file_left = self._boundaries[file_id]
        file_right = self._boundaries[file_id + 1]

        piece_left = piece_id * self._piece_length
        piece_right = min((piece_id + 1) * self._piece_length, self._boundaries[-1])

        intersection_left = max(file_left, piece_left)
        intersection_right = min(file_right, piece_right)

        if intersection_left >= intersection_right: 
            return
        
        file_offset = intersection_left - file_left
        piece_offset = intersection_left - piece_left
        intersection_length = intersection_right - intersection_left

        return (file_offset, piece_offset, intersection_length)

    def _get_expected_length(self, piece_id: int) -> int:
        return min(
            self._piece_length,
            self._boundaries[-1] - piece_id * self._piece_length
        )


