"""Exact top-k rankings for finite binary32 vectors, using Python or C11.

DenseIndex(rows).search(query, k=10) returns (input row number, score)
pairs, breaking exact ties in input order. See README.md for score display,
layout choices, memory costs and examples.
"""

from __future__ import annotations

import ctypes as ct
import heapq
import math
import operator
import shutil
import subprocess
import sys
import tempfile
from array import array
from fractions import Fraction
from functools import lru_cache
from itertools import chain
from pathlib import Path


_LIMIT = (1 << 32) - 1
_SOURCE = Path(__file__).resolve().with_name("kernel.c")


def _dimension(n):
    n = operator.index(n)
    if not 1 <= n <= _LIMIT:
        raise ValueError("dimension must be positive and fit in uint32")
    return n


def _metric(metric):
    if metric not in ("dot", "cosine"):
        raise ValueError("expected 'dot' or 'cosine'")
    return metric


def _values(seq):
    if isinstance(seq, (str, bytes, bytearray)):
        raise TypeError("supply an iterable of real coordinates")
    if type(seq) is array and seq.typecode == "f":
        return seq
    try:
        return array("f", seq)
    except OverflowError as exc:
        raise ValueError("coordinate outside finite binary32") from exc


def _status(code):
    if code == 1:
        raise ValueError("all inputs must be finite after binary32 conversion")
    if code == 2:
        raise RuntimeError("native kernel requires round-to-nearest and gradual underflow")
    if code == 3:
        raise ValueError("shape outside supported range")
    if code == 4:
        raise MemoryError("could not allocate the native top-k heap")
    if code:
        raise RuntimeError(f"unexpected native error {code}")


@lru_cache(maxsize=1)
def _library():
    """Compile once per process into a temporary directory, never at import."""
    cc = shutil.which("cc") or shutil.which("clang") or shutil.which("gcc")
    if not cc or sys.platform == "win32" or ct.sizeof(ct.c_void_p) < 8:
        return None, "a 64-bit POSIX C11 compiler is required"
    if any(array(c).itemsize != n for c, n in (("f", 4), ("d", 8), ("I", 4))):
        return None, "unsupported native array layout"
    try:
        with tempfile.TemporaryDirectory(prefix="vectorlab-") as tmp:
            target = str(Path(tmp, "scan.so"))
            flags = ["-std=c11", "-O3", "-fPIC", "-fno-fast-math", "-ffp-contract=on"]
            if sys.platform == "darwin":
                flags += ["-dynamiclib"]
                if shutil.which("xcrun"):
                    sdk = subprocess.check_output(["xcrun", "--show-sdk-path"], text=True,
                                                  stderr=subprocess.DEVNULL).strip()
                    flags += ["-isysroot", sdk]
            else:
                flags += ["-shared"]
            proc = subprocess.run([cc, *flags, str(_SOURCE), "-lm", "-o", target],
                                  capture_output=True, text=True)
            if proc.returncode:
                return None, proc.stderr.strip()
            lib = ct.CDLL(target)
            P, I, Z = ct.c_void_p, ct.c_int, ct.c_size_t
            lib.vl_ready.argtypes = []
            lib.vl_lanes.argtypes = []
            lib.vl_neon.argtypes = []
            lib.vl_fast.argtypes = [P, Z]
            lib.vl_pack.argtypes = [P, Z, Z, I, P, P]
            lib.vl_bounds.argtypes = [P, P, Z, Z, I, Z, P, P]
            lib.vl_search.argtypes = [P, P, Z, Z, I, P, Z, Z, I, P, P, P, Z, P, P]
            if not lib.vl_ready():
                return None, "unsupported floating-point environment"
            return lib, ""
    except (OSError, subprocess.SubprocessError) as exc:
        return None, str(exc)


def _addr(buf):
    return buf.buffer_info()[0]


def _batches(rows, d, count):
    batch = array("f")
    seen = 0
    for row in rows:
        values = _values(row)
        if len(values) != d:
            raise ValueError(f"expected {d} coordinates per vector")
        batch.extend(values)
        seen += 1
        if seen == count:
            yield batch
            batch = array("f")
            seen = 0
    if seen:
        yield batch


def _units(x):
    a, b = x.as_integer_ratio()
    return a << (150-b.bit_length())


def _python_search(values, n, d, query, k, cosine, ids_only):
    """Exact bounded-heap fallback without a compiler."""
    q = tuple(map(_units, query))
    q2 = sum(x*x for x in q) if cosine else 0

    def candidates():
        for i in range(n):
            x = map(_units, values[i*d:(i+1)*d])
            if cosine:
                x = tuple(x)
            dot = sum(a*b for a, b in zip(q, x))
            if cosine:
                norm = sum(a*a for a in x)
                key = Fraction(dot*abs(dot), norm) if norm else 0
                score = dot/(math.sqrt(q2)*math.sqrt(norm)) if dot else 0.0
                score = max(-1.0, min(1.0, score))
            else:
                key = dot
                score = math.ldexp(float(dot), -298)
            yield key, -i, score

    winners = heapq.nlargest(k, candidates())
    if ids_only:
        return [-i for _, i, _ in winners]
    return [(-i, s) for _, i, s in winners]


class DenseIndex:
    """Reusable dense index with exact ordering of finite binary32 inputs.

    backend='auto' tries a C11 build at construction, then falls back to
    stdlib. Use 'native' to require the kernel or 'python' to skip compilation.
    layout='packed' interleaves groups of rows. 'rows' uses row-major storage.
    Dimension is inferred except when constructing from an empty iterable.
    """

    def __init__(self, rows, *, dimension=None, metric="cosine",
                 backend="auto", layout="packed", precision="auto", block_size=0):
        it = iter(rows)
        if dimension is None:
            try:
                first = _values(next(it))
            except StopIteration as exc:
                raise ValueError("empty input needs an explicit dimension") from exc
            dimension = len(first)
            it = chain((first,), it)
        self._init(dimension, metric, backend, layout, precision)
        # Each full chunk must contain a whole number of panels.
        chunk = self._lanes * max(1, 65536 // (self._lanes*self.dimension))
        for batch in _batches(it, self.dimension, chunk):
            self._append(batch)
        self._group(block_size)

    @classmethod
    def from_flat(cls, values, dimension, *, metric="cosine",
                  backend="auto", layout="packed", precision="auto", block_size=0):
        """Build from a row-major flat iterable. array('f') avoids extra parsing."""
        obj = cls.__new__(cls)
        obj._init(dimension, metric, backend, layout, precision)
        a = _values(values)
        if len(a) % obj.dimension:
            raise ValueError("flat length is not divisible by dimension")
        if a:
            obj._append(a, single=True)
        obj._group(block_size)
        return obj

    def _init(self, dimension, metric, backend, layout, precision):
        if precision not in ("auto", "double"):
            raise ValueError("precision must be 'auto' or 'double'")
        if backend not in ("auto", "native", "python") or layout not in ("rows", "packed"):
            raise ValueError("invalid backend or layout")
        self._dimension = _dimension(dimension)
        self._metric = _metric(metric)
        self._lib = None
        if backend != "python":
            self._lib, problem = _library()
            if self._lib is None and backend == "native":
                raise RuntimeError(f"native build unavailable: {problem}")
        self._packed = self._lib is not None and layout=="packed"
        self._lanes = self._lib.vl_lanes() if self._packed else 1
        self._fast = precision=="auto" and self.dimension<=4096
        self._data, self._norms = array("f"), array("d")
        self._n = 0

    @property
    def dimension(self):
        return self._dimension

    @property
    def metric(self):
        return self._metric

    @property
    def backend(self):
        return "native" if self._lib else "python"

    @property
    def layout(self):
        return "packed" if self._packed else "rows"

    @property
    def nbytes(self):
        """Logical bytes of the coordinate and norm buffers, including padding."""
        return sum(len(a)*a.itemsize for a in
                   (self._data, self._norms, self._pivots, self._radii))

    @property
    def block_size(self):
        return self._block

    def _group(self, block):
        block = operator.index(block)
        if block < 0 or block > _LIMIT or block % 8:
            raise ValueError("block_size must be zero or a positive multiple of 8")
        self._block = block if self._lib else 0
        groups = (self._n+block-1)//block if self._block else 0
        self._pivots = array("f", [0.0])*(groups*self.dimension)
        self._radii = array("d", [0.0])*(2*groups)
        if groups:
            _status(self._lib.vl_bounds(_addr(self._data), _addr(self._norms), self._n,
                                        self.dimension, self._packed, block,
                                        _addr(self._pivots), _addr(self._radii)))

    def __len__(self):
        return self._n

    def _append(self, batch, single=False):
        n = len(batch)//self.dimension
        if n+self._n > _LIMIT:
            raise ValueError("row count must fit in uint32")
        if self._lib:
            pad = (-n)%self._lanes
            out = array("f", [0.0])*((n+pad)*self.dimension)
            norms = array("d", [0.0])*n
            # Keep an exported view while ctypes releases the GIL.
            with memoryview(batch):
                _status(self._lib.vl_pack(_addr(batch), n, self.dimension, self._packed,
                                          _addr(out), _addr(norms)))
            if self._fast and not self._lib.vl_fast(_addr(out),len(out)):
                self._fast = False
            if single:
                self._data, self._norms = out, norms
            else:
                self._data.extend(out)
                self._norms.extend(norms)
        else:
            if not all(map(math.isfinite, batch)):
                raise ValueError("all inputs must be finite after binary32 conversion")
            self._data.extend(batch)
        self._n += n

    def _search_batch(self, q, k, cosine, ids_only):
        m = len(q)//self.dimension
        if not self._lib:
            if not all(map(math.isfinite, q)):
                raise ValueError("all inputs must be finite after binary32 conversion")
            d = self.dimension
            return [_python_search(self._data, self._n, d, q[j:j+d], k, cosine, ids_only)
                    for j in range(0, len(q), d)], (0,0,0,0,0)
        indices = array("I", [0])*(m*k)
        scores = None if ids_only else array("d", [0.0])*(m*k)
        counters = (ct.c_uint64 * 5)()
        _status(self._lib.vl_search(_addr(self._data), _addr(self._norms), self._n,
                                    self.dimension, int(self._packed)+2*int(self._fast), _addr(q), m, k, cosine,
                                    _addr(indices), None if ids_only else _addr(scores),
                                    counters, self._block, _addr(self._pivots),
                                    _addr(self._radii)))
        answer = []
        for i in range(m):
            sl = slice(i*k, (i+1)*k)
            answer.append(list(indices[sl]) if ids_only else list(zip(indices[sl], scores[sl])))
        return answer, tuple(counters)

    def search_many(self, queries, k=10, metric=None, *, ids_only=False, with_stats=False):
        """Return one ordered list per query, without allocating an all-pairs matrix."""
        k = operator.index(k)
        if k < 0:
            raise ValueError("k must be nonnegative")
        k = min(k, self._n)
        cosine = _metric(self.metric if metric is None else metric) == "cosine"
        result = []
        total = [0, 0, 0, 0, 0]
        for q in _batches(queries, self.dimension, 16):
            rows, rechecks = self._search_batch(q, k, cosine, ids_only)
            result.extend(rows)
            total = [x+y for x,y in zip(total, rechecks)]
        if with_stats:
            return result, {"backend": self.backend, "layout": self.layout,
                            "queries": len(result), "rows": len(self),
                            "exact_rechecks": total[0] if self._lib else None,
                            "double_rechecks": total[1] if self._lib else None,
                            "fast_queries": total[2],
                            "skipped_rows": total[3], "block_size": self.block_size,
                            "filtered_rows": total[4],
                            "neon": bool(self._lib and self._lib.vl_neon())}
        return result

    def search(self, query, k=10, metric=None, *, ids_only=False):
        return self.search_many((query,), k, metric, ids_only=ids_only)[0]
