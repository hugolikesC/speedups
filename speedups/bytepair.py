"""Count two chosen byte values with an optional caller-supplied C library."""

from __future__ import annotations

from os import PathLike, fspath


__all__ = ["BytePair"]
_THRESHOLD = 2048


def _bind(path):
    # Keep ctypes and native loading off the standard-library counting path.
    from ctypes import (
        CDLL, POINTER, addressof, c_char_p, c_int, c_size_t, c_ubyte, c_uint64, c_void_p,
    )
    from pathlib import Path

    library = CDLL(str(Path(path).resolve(strict=True)))
    library.pair_uses_neon.argtypes = ()
    library.pair_uses_neon.restype = c_int
    library.scan_pair.argtypes = (c_void_p, c_size_t, c_ubyte, c_ubyte, POINTER(c_uint64))
    library.scan_pair.restype = None
    backend = "neon" if library.pair_uses_neon() else "portable"
    return backend, (library, c_uint64 * 2, c_char_p, c_ubyte.from_buffer, addressof)


class BytePair:
    """Count two integer byte values, preserving their order and multiplicity.

    Both targets must be plain integers from 0 to 255. Equal targets give
    the same count twice. Omit library to use built-in counts exclusively.
    Pass an explicit trusted path to a shared library compiled from the
    bundled pair.c to use the native counter on 2,048 bytes or more.

    Independent callers can share a counter. Keep each input stable until
    its call returns. A native scan can release the interpreter lock.
    """

    __slots__ = ("_first", "_second", "_backend", "_native")

    def __init__(
        self,
        first: int,
        second: int,
        library: str | PathLike[str] | None = None,
    ) -> None:
        for value in (first, second):
            if type(value) is not int:
                raise TypeError("each byte must be a plain integer")
            if not 0 <= value <= 255:
                raise ValueError("each byte must be in 0..255")
        self._backend, self._native = ("builtin", None) if library is None else _bind(library)
        self._first, self._second = first, second

    @property
    def first(self) -> int:
        """The byte value counted in the first result."""
        return self._first

    @property
    def second(self) -> int:
        """The byte value counted in the second result."""
        return self._second

    @property
    def backend(self) -> str:
        """Configured implementation for large inputs, 'builtin', 'portable' or 'neon'."""
        return self._backend

    def count(self, data: bytes | bytearray, length: int | None = None) -> tuple[int, int]:
        """Return the two counts in a plain bytes or bytearray input.

        With length, scan only the first length bytes. The prefix length must
        be a plain integer from zero through len(data). No payload is sliced.
        The built-in path makes only one pass when the targets coincide.
        """
        if type(data) is not bytes and type(data) is not bytearray:
            raise TypeError("expected plain bytes or bytearray")
        size = len(data)
        if length is None:
            length = size
        elif type(length) is not int:
            raise TypeError("length must be a plain integer")
        elif length < 0 or length > size:
            raise ValueError("length out of bounds")

        first, second = self._first, self._second
        if self._native is not None and length >= _THRESHOLD:
            library, result_type, string, start, address = self._native
            result = result_type()
            if type(data) is bytes:
                library.scan_pair(string(data), length, first, second, result)
            else:
                # Pin the allocation for the entire call, including while the
                # GIL is released. Recheck size after acquiring the export.
                with memoryview(data) as view:
                    if length > view.nbytes:
                        raise ValueError("buffer shrank before export")
                    pointer = address(start(view))
                    library.scan_pair(pointer, length, first, second, result)
            return result[0], result[1]

        if length == size:
            a = data.count(first)
            return a, a if first == second else data.count(second)
        a = data.count(first, 0, length)
        return a, a if first == second else data.count(second, 0, length)

    def count_file(
        self,
        path: str | bytes | PathLike[str] | PathLike[bytes],
        block_size: int = 1048576,
    ) -> tuple[int, int]:
        """Count raw bytes in a local file, reading a private block at a time.

        The block size must be a positive plain integer. Each call opens
        and closes its own binary stream. File errors propagate.
        """
        if type(block_size) is not int:
            raise TypeError("block size must be a plain integer")
        if block_size <= 0:
            raise ValueError("block size must be positive")
        a = b = 0
        with open(fspath(path), "rb", buffering=0) as source:
            buf = bytearray(block_size)
            while True:
                n = source.readinto(buf)
                if n is None:
                    raise BlockingIOError("read would block")
                if not n:
                    return a, b
                x, y = self.count(buf, n)
                a += x
                b += y
