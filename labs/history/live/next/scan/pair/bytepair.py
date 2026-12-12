"""Count any two byte values, with an optional explicitly loaded C11 library."""

from os import fspath


_THRESHOLD = 2048


def _bind(path):
    from ctypes import CDLL, byref, c_char_p, c_int, c_size_t, c_ubyte, c_uint64, c_void_p, POINTER
    from pathlib import Path

    library = CDLL(str(Path(path).resolve(strict=True)))
    library.pair_uses_neon.argtypes = ()
    library.pair_uses_neon.restype = c_int
    library.scan_pair.argtypes = (c_void_p, c_size_t, c_ubyte, c_ubyte, POINTER(c_uint64))
    library.scan_pair.restype = None
    backend = "neon" if library.pair_uses_neon() else "portable"
    return backend, (library.scan_pair, c_uint64 * 2, c_char_p, c_ubyte.from_buffer, byref)


class BytePair:
    """Reusable counter for two integer byte values, in the order supplied."""

    __slots__ = ("_first", "_second", "_backend", "_native")

    def __init__(self, first: int, second: int, library=None):
        for value in (first, second):
            if type(value) is not int:
                raise TypeError("each byte must be a plain integer")
            if not 0 <= value <= 255:
                raise ValueError("each byte must be in 0..255")
        self._first, self._second = first, second
        if library is None:
            self._backend, self._native = "builtin", None
        else:
            self._backend, self._native = _bind(library)

    @property
    def first(self):
        return self._first

    @property
    def second(self):
        return self._second

    @property
    def backend(self):
        """Configured implementation for inputs of at least 2,048 bytes."""
        return self._backend

    def count(self, data, length=None) -> tuple[int, int]:
        """Count each target in the first length bytes, defaulting to all data."""
        if type(data) is not bytes and type(data) is not bytearray:
            raise TypeError("expected plain bytes or bytearray")
        size = len(data)
        if length is None:
            length = size
        elif type(length) is not int:
            raise TypeError("length must be a plain integer")
        elif length < 0 or length > size:
            raise ValueError("length out of bounds")

        if self._native is not None and length >= _THRESHOLD:
            scan, result_type, string, pin, byref = self._native
            out = result_type()
            if type(data) is bytes:
                source = string(data)
            else:
                # Acquire a resize-blocking export, then recheck capacity
                # in case the bytearray shrank before the export.
                start = pin(data)
                if length > len(data):
                    raise ValueError("buffer shrank before export")
                source = byref(start)
            scan(source, length, self._first, self._second, out)
            return out[0], out[1]
        if length == size:
            return data.count(self._first), data.count(self._second)
        return data.count(self._first, 0, length), data.count(self._second, 0, length)

    def count_file(self, path, block_size: int = 1048576) -> tuple[int, int]:
        """Read one binary file with a private reusable block."""
        if type(block_size) is not int:
            raise TypeError("block size must be a plain integer")
        if block_size <= 0:
            raise ValueError("block size must be positive")
        a = b = 0
        with open(fspath(path), "rb", buffering=0) as source:
            buf = bytearray(block_size)
            while n := source.readinto(buf):
                x, y = self.count(buf, n)
                a += x
                b += y
        return a, b
