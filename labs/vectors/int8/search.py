"""Exact fixed-dimensional signed-byte dot-product top k. Python 3.10+."""
from array import array
import ctypes as ct
import functools
import operator
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile


class _Hit(ct.Structure):
    _fields_ = [('score', ct.c_int64), ('row', ct.c_size_t)]


BACKENDS = {'native': 'i8_topk', 'portable': 'i8_auto', 'scalar': 'i8_scalar'}


@functools.lru_cache(maxsize=1)
def load():
    """Build and load once per process, including the measurement baselines."""
    cc = shlex.split(os.environ.get('CC', 'cc'))
    if sys.platform == 'darwin' and not os.environ.get('SDKROOT'):
        sdk = subprocess.check_output(['xcrun', '--show-sdk-path'], text=True).strip()
        cc += ['-isysroot', sdk]
    src = Path(__file__).with_name('topk.c').resolve()
    opts = ['-std=c11', '-O3', '-fPIC', '-Wall', '-Wextra']
    macros = subprocess.check_output(cc+['-dM', '-E', '-x', 'c', '-'], input=b'')
    novec = (['-fno-vectorize', '-fno-slp-vectorize'] if b'__clang__' in macros
             else ['-fno-tree-vectorize'])
    shared = '-dynamiclib' if sys.platform == 'darwin' else '-shared'
    with tempfile.TemporaryDirectory(prefix='int8-') as tmp:
        objects = []
        for backend, name in BACKENDS.items():
            target = str(Path(tmp) / (backend+'.o'))
            args = cc+opts+['-DI8_NAME='+name]
            if backend != 'native':
                args += ['-DI8_PORTABLE']
            if backend == 'scalar':
                args += novec
            subprocess.run(args+['-c', str(src), '-o', target], check=True)
            objects.append(target)
        lib = str(Path(tmp) / 'topk.so')
        subprocess.run(cc+[shared]+objects+['-o', lib], check=True)
        dll = ct.CDLL(lib)
    dll.i8_backend.restype = ct.c_char_p
    dll.i8_batch.argtypes = [ct.c_char_p, ct.c_size_t, ct.c_size_t, ct.c_char_p,
                             ct.c_size_t, ct.c_size_t, ct.POINTER(_Hit), ct.c_int]
    dll.i8_batch.restype = ct.c_int
    for fn in BACKENDS.values():
        call = getattr(dll, fn)
        call.argtypes = [ct.c_char_p, ct.c_size_t, ct.c_size_t,
                         ct.c_char_p, ct.c_size_t, ct.POINTER(_Hit)]
        call.restype = ct.c_int
    return dll


def _exponent(e):
    e = operator.index(e)
    if not -1074 <= e <= 1023:
        raise ValueError('binary exponent outside [-1074, 1023]')
    return e


def pack(values, *, exponent=0):
    """Lossless encoding of numbers on the signed-byte grid q * 2**exponent.

    Bytes already contain two's-complement codes and pass through unchanged.
    Iterable numbers must be Python ints or finite floats. Reject off-grid
    components and out-of-range codes instead of rounding or clipping them.
    """
    e = _exponent(exponent)
    if isinstance(values, bytes):
        return values
    if not e and isinstance(values, memoryview) and values.ndim == 1 and values.format == 'b':
        return values.tobytes()
    if not e and type(values) in (list, tuple):
        # array checks signed bounds during conversion. Non-integers may
        # still be exact grid points, handled by the ratio path below.
        try:
            return array('b', values).tobytes()
        except (OverflowError, TypeError):
            pass
    result = bytearray()
    for value in values:
        if isinstance(value, int) and e == 0:
            code = value
        else:
            if not isinstance(value, (float, int)):
                raise TypeError('expected an int or float component')
            try:
                num, den = value.as_integer_ratio()
            except (OverflowError, ValueError) as exc:
                raise ValueError('nonfinite component') from exc
            code, rem = divmod(num << max(-e, 0), den << max(e, 0))
            if rem:
                raise ValueError('component is off the requested grid')
        if code < -128 or code > 127:
            raise ValueError('code exceeds int8 range')
        result.append(code & 255)
    return bytes(result)


class Int8Index:
    """Row IDs are zero-based. Scores are exact integer sums of code products."""

    def __init__(self, rows, *, exponent=0, backend='native'):
        e = _exponent(exponent)
        dimension = None
        data = bytearray()
        for row in rows:
            encoded = pack(row, exponent=e)
            if dimension is None:
                dimension = len(encoded)
            if len(encoded) != dimension:
                raise ValueError('rows have different lengths')
            data.extend(encoded)
        if dimension is None:
            raise ValueError('empty input needs from_packed with a dimension')
        self._init(bytes(data), dimension, e, backend)

    @classmethod
    def from_packed(cls, data, dimension, *, exponent=0, backend='native'):
        """Reuse immutable row-major bytes containing signed component codes."""
        obj = cls.__new__(cls)
        obj._init(data, operator.index(dimension), _exponent(exponent), backend)
        return obj

    def _init(self, data, dimension, exponent, backend):
        if not isinstance(data, bytes):
            raise TypeError('packed data must be immutable bytes')
        if dimension <= 0 or len(data) % dimension:
            raise ValueError('invalid dimension or partial row')
        if dimension >= (1 << 49):
            raise OverflowError('dimension exceeds signed 64-bit scoring limit')
        if backend not in BACKENDS:
            raise ValueError('unknown backend')
        self._d = dimension
        self._n = len(data)//dimension
        self._data = data
        self._exponent = exponent
        self._fn = getattr(load(), BACKENDS[backend])
        self._batch = load().i8_batch if backend == 'native' else None

    def search(self, query, k=10):
        """Return up to k (row ID, integer score) pairs, best first."""
        k = operator.index(k)
        if k < 0:
            raise ValueError('k must be nonnegative')
        query = pack(query, exponent=self._exponent)
        if len(query) != self._d:
            raise ValueError('query dimension mismatch')
        k = min(k, self._n)
        if not k:
            return []
        hits = (_Hit*k)()
        if self._fn(self._data, self._n, self._d, query, k, hits):
            raise ValueError('invalid native search arguments')
        return [(h.row, h.score) for h in hits]

    def search_many(self, queries, k=10, *, grouped=True):
        """Return one stable top k per query. Grouping shares row loads."""
        k = operator.index(k)
        if k < 0:
            raise ValueError('k must be nonnegative')
        if self._batch is None:
            return [self.search(q, k) for q in queries]
        qs = [pack(q, exponent=self._exponent) for q in queries]
        if any(len(q) != self._d for q in qs):
            raise ValueError('query dimension mismatch')
        k = min(k, self._n)
        if not k or not qs:
            return [[] for q in qs]
        count = len(qs)*k
        hits = (_Hit*count)()
        if self._batch(self._data, self._n, self._d, b''.join(qs),
                       len(qs), k, hits, int(bool(grouped))):
            raise ValueError('invalid native batch arguments')
        return [[(h.row, h.score) for h in hits[i:i+k]] for i in range(0, count, k)]
