"""Build or load the optional C++17 static range-selection backend."""

from __future__ import annotations

import argparse
import ctypes as C
import shutil
import subprocess
import struct
import sys
import weakref
from array import array
from contextlib import contextmanager
from operator import index
from pathlib import Path
from tempfile import TemporaryDirectory

if array("q").itemsize != 8 or C.sizeof(C.c_longlong) != 8:
    raise RuntimeError("this backend requires 64-bit signed long long")

_MIN = -(1 << 63)
_MAX = (1 << 63) - 1
_MAX_SIZE = (1 << 32) - 1


def compiler():
    return shutil.which("c++") or shutil.which("clang++") or shutil.which("g++")


def build(path, cxx=None, *, compare=False):
    """Compile into a new file. Set compare=True to include benchmark baselines."""
    cxx = cxx or compiler()
    if not cxx:
        raise RuntimeError("building the optional backend requires a C++17 compiler")
    source = Path(__file__).resolve().with_name("range_index.cpp")
    path = Path(path)
    if path.is_symlink() or path.exists():
        raise FileExistsError("choose an unused output path")
    target = path.resolve()
    flags = ["-dynamiclib"] if sys.platform == "darwin" else ["-shared", "-fPIC"]
    if sys.platform == "darwin" and shutil.which("xcrun"):
        sdk = subprocess.check_output(["xcrun", "--show-sdk-path"], text=True).strip()
        if sdk:
            flags.extend(["-isysroot", sdk])
    if compare:
        flags.append("-DRANGE_COMPARE")
    subprocess.run([cxx, "-O3", "-std=c++17", "-Wall", "-Wextra", *flags,
                    str(source), "-o", str(target)], check=True)
    return target


def _pack_sequence(items):
    """Use the standard library's bulk converter, bounding temporary arguments."""
    if type(items) not in (list, tuple) or len(items) < 128:
        return array("q", items)
    n = len(items)
    if n > _MAX_SIZE:
        raise OverflowError("too many input integers")
    out = array("q", [0]) * n
    chunk = 65536
    try:
        if n <= chunk:
            struct.pack_into(f"{n}q", out, 0, *items)
        else:
            for i in range(0, n, chunk):
                count = min(n - i, chunk)
                struct.pack_into(f"{count}q", out, i * 8, *items[i:i + count])
    except struct.error as exc:
        if any(not hasattr(type(x), "__index__") for x in items):
            raise TypeError("expected integer samples or queries") from exc
        raise OverflowError("could not pack signed 64-bit integers") from exc
    return out


def _snapshot(items, *, rows=False):
    """Return a private, aligned array of signed 64-bit integers."""
    try:
        view = memoryview(items)
    except TypeError:
        if not rows:
            return _pack_sequence(items)
    else:
        if hasattr(items, "mask"):
            raise TypeError("masked buffers are unsupported")
        shape_ok = (view.ndim == 2 and view.shape[1] == 3) if rows else view.ndim == 1
        if not shape_ok:
            raise TypeError("expected (m, 3) query rows" if rows else "expected 1-D samples")
        fmt = view.format.lstrip("@=<>!")
        if len(fmt) != 1 or fmt not in "bBhHiIlLqQnN":
            raise TypeError("expected an integer buffer")
        if not rows and view.shape[0] > _MAX_SIZE:
            raise OverflowError("too many samples")
        if fmt in "lqn" and view.itemsize == 8:
            result = array("q")
            if view.nbytes:
                result.frombytes(view.cast("B") if view.c_contiguous else view.tobytes())
                if view.format[0] in (">!" if sys.byteorder == "little" else "<"):
                    result.byteswap()
            return result
        # For narrow or unsigned buffers perform checked integer conversion.
        # An array('q', bytes) constructor would instead reinterpret raw bytes.
        if isinstance(items, memoryview):
            items = items.tolist()
        if not rows:
            return array("q", iter(items))

    flat = []
    for i, j, k in items:
        flat.extend((i, j, k))
    return _pack_sequence(flat)


def _check(status):
    if status == 0:
        return
    if status == 1:
        raise IndexError("invalid interval or rank")
    if status == 2:
        raise MemoryError("native allocation failed")
    if status == 3:
        raise OverflowError("native size limit exceeded")
    if status == 4:
        raise ValueError("comparison histogram requires max - min <= 65535")
    raise RuntimeError("unknown native status")


def _fn(lib, name, result, *args):
    fn = getattr(lib, name)
    fn.restype = result
    fn.argtypes = args
    return fn


class Backend:
    """Load a trusted library produced from this folder's range_index.cpp."""
    def __init__(self, path):
        lib = C.CDLL(str(Path(path).resolve()))
        self._library = lib
        ptr, size, ll = C.c_void_p, C.c_size_t, C.c_longlong
        self._create = _fn(lib, "rn_create", C.c_int, ptr, size, C.POINTER(ptr))
        self._free = _fn(lib, "rn_free", None, ptr)
        self._distinct = _fn(lib, "rn_distinct", C.c_uint64, ptr)
        self._bytes = _fn(lib, "rn_routing_bytes", C.c_uint64, ptr)
        self._select = _fn(lib, "rn_select", C.c_int, ptr, ptr, size, ptr)
        self._less = _fn(lib, "rn_less", C.c_int, ptr, ll, ll, ll, C.POINTER(ll))
        self._direct = (_fn(lib, "rn_direct", C.c_int, ptr, size, ptr, size, C.c_int, ptr)
                        if hasattr(lib, "rn_direct") else None)

    def index(self, samples):
        return NativeIndex(self, samples)

    def direct(self, samples, queries, method):
        """Run one of the comparison methods when compiled with compare=True."""
        if self._direct is None:
            raise RuntimeError("benchmark methods were omitted at compile time")
        mode = ("partition", "histogram", "banked", "blocked").index(method)
        data = _snapshot(samples)
        batch = _snapshot(queries, rows=True)
        count = len(batch) // 3
        out = array("q", [0]) * count
        _check(self._direct(data.buffer_info()[0], len(data), batch.buffer_info()[0],
                            count, mode, out.buffer_info()[0]))
        return out.tolist()


class NativeIndex:
    """Immutable snapshot supporting zero-based selection in half-open intervals."""
    __slots__ = ("_backend", "_address", "_n", "__weakref__")

    def __init__(self, backend, samples):
        if hasattr(self, "_address"):
            raise TypeError("index is already initialized")
        data = _snapshot(samples)
        self._backend = backend
        self._n = len(data)
        address = C.c_void_p()
        _check(backend._create(data.buffer_info()[0], self._n, C.byref(address)))
        self._address = address.value
        # A live method retains self even while a ctypes call releases the GIL.
        # No explicit close can free the index under a concurrent reader.
        try:
            release = weakref.finalize(self, backend._free, self._address)
        except BaseException:
            backend._free(self._address)
            raise
        release.atexit = False

    def __setattr__(self, name, value):
        if hasattr(self, "_address"):
            raise AttributeError("native indexes are immutable")
        object.__setattr__(self, name, value)

    def __delattr__(self, name):
        raise AttributeError("native indexes are immutable")

    def __copy__(self):
        return self

    def __deepcopy__(self, memo):
        return self

    def __reduce_ex__(self, protocol):
        raise TypeError("native pointers cannot be serialized")

    def __len__(self):
        return self._n

    @property
    def distinct(self):
        return self._backend._distinct(self._address)

    @property
    def routing_bytes(self):
        """Logical bytes in digit arrays, checkpoints and scatter offsets."""
        return self._backend._bytes(self._address)

    def kth_many(self, queries):
        """Return a list of kth values from an iterable of (start, stop, k) rows."""
        batch = _snapshot(queries, rows=True)
        count = len(batch) // 3
        out = array("q", [0]) * count
        _check(self._backend._select(self._address, batch.buffer_info()[0],
                                     count, out.buffer_info()[0]))
        return out.tolist()

    def _bounds(self, start, stop):
        i, j = index(start), index(stop)
        if not 0 <= i <= j <= self._n:
            raise IndexError("invalid interval")
        return i, j

    def kth(self, start, stop, k):
        i, j = self._bounds(start, stop)
        rank = index(k)
        if not 0 <= rank < j - i:
            raise IndexError("invalid rank")
        return self.kth_many([(i, j, rank)])[0]

    def median_low(self, start, stop):
        i, j = self._bounds(start, stop)
        return self.kth(i, j, (j - i - 1) // 2)

    def _below(self, i, j, value):
        if value <= _MIN:
            return 0
        if value > _MAX:
            return j - i
        answer = C.c_longlong()
        _check(self._backend._less(self._address, i, j, value, C.byref(answer)))
        return answer.value

    def count_less(self, start, stop, value):
        i, j = self._bounds(start, stop)
        return self._below(i, j, index(value))

    def count(self, start, stop, low, high):
        i, j = self._bounds(start, stop)
        lo, hi = index(low), index(high)
        if lo >= hi:
            return 0
        return self._below(i, j, hi) - self._below(i, j, lo)


@contextmanager
def temporary_backend(*, compare=False):
    """Build once and use the library inside a temporary directory."""
    with TemporaryDirectory() as folder:
        target = build(Path(folder) / "range_index.so", compare=compare)
        yield Backend(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", help="new shared library path")
    args = parser.parse_args()
    build(args.output)
