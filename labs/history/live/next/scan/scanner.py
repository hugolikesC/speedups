"""Explicit ctypes binding for the local scan.c library. No build on import."""

import ctypes
from pathlib import Path


_Pair = ctypes.c_uint64 * 2


class Scanner:
    def __init__(self, libpath):
        library = ctypes.CDLL(str(Path(libpath).resolve(strict=True)))
        library.scan_uses_neon.argtypes = ()
        library.scan_uses_neon.restype = ctypes.c_int
        self.backend = "neon" if library.scan_uses_neon() else "portable"
        self._scan = library.scan_lf_tab
        self._scan.argtypes = (ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_uint64))
        self._scan.restype = None

    def count(self, buffer, length: int) -> tuple[int, int]:
        """Return (LF, TAB) over the first length bytes, without slicing the data."""
        if type(length) is not int:
            raise TypeError("length must be a plain integer")
        immutable = type(buffer) is bytes
        if type(buffer) is memoryview:
            if (buffer.readonly or not buffer.c_contiguous or buffer.ndim != 1
                    or buffer.itemsize != 1):
                raise TypeError("expected a writable contiguous one-dimensional byte view")
        elif not immutable and type(buffer) is not bytearray:
            raise TypeError("expected bytes, bytearray or a writable byte view")
        if length < 0 or length > len(buffer):
            raise ValueError("length out of bounds")
        if not length:
            return 0, 0
        result = _Pair()
        if immutable:
            self._scan(ctypes.c_char_p(buffer), length, result)
        else:
            # from_buffer pins the allocation until the call returns. Recheck
            # capacity after pinning in case the bytearray shrank before export.
            pin = ctypes.c_ubyte.from_buffer(buffer)
            if length > len(buffer):
                raise ValueError("buffer shrank before the scan")
            self._scan(ctypes.byref(pin), length, result)
        return result[0], result[1]

    def count_file(self, path, block_size: int = 1024 * 1024) -> tuple[int, int]:
        """Read a binary file in bounded chunks, accumulating in Python integers."""
        if type(block_size) is not int or block_size <= 0:
            raise ValueError("positive integer block size required")
        block = bytearray(block_size)
        lf = tabs = 0
        with open(path, "rb", buffering=0) as source:
            while n := source.readinto(block):
                a, b = self.count(block, n)
                lf += a
                tabs += b
        return lf, tabs
