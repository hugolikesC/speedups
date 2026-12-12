"""Reusable conjunctions with exact counts and sums over arbitrary groups."""
from array import array
import ctypes as ct
from pathlib import Path
import sys


def _mask(n, value):
    if type(value) is not int or value < 0 or value.bit_length() > n:
        raise ValueError("expected a nonnegative record mask within the universe")
    return value


def _terms(size, filters):
    terms = []
    for required, excluded in filters:
        indices = []
        for delta, where in ((0, required), (size, excluded)):
            for i in where:
                if type(i) is not int or not 0 <= i < size:
                    raise ValueError("filter column index outside the input columns")
                indices.append(i + delta)
        terms.append(tuple(indices))
    return tuple(terms)


class Panel:
    """Each filter is (required_column_indices, excluded_column_indices).

    The first pair of each result gives count and total weight after filtering.
    Additional pairs apply each supplied group mask to the same selection.
    Weight planes run low bit first. None assigns unit weight, () assigns zero.
    A new iterable of filters can replace the defaults for one call.
    """

    def __init__(self, n, columns, filters=(), *, groups=(), weight_planes=None):
        if type(n) is not int or n < 0:
            raise ValueError("expected a nonnegative row count")
        self.n = n
        universe = (1 << n) - 1
        self.groups = (universe,) + tuple(_mask(n, g) for g in groups)
        cols = tuple(_mask(n, c) for c in columns)
        self.columns = cols + tuple(universe ^ c for c in cols)
        self.terms = _terms(len(cols), filters)
        if weight_planes is None:
            weight_planes = (universe,)
        variable = []
        self.constant = 0
        for b, raw in enumerate(weight_planes):
            plane = _mask(n, raw)
            if not plane:
                continue
            if plane == universe:
                self.constant |= 1 << b
            else:
                variable.append((plane, 1 << b))
        self.variable = tuple(variable)

    def python(self, filters=None):
        """Python integer baseline using the same preprocessed expressions."""
        result = []
        unit = not self.variable and len(self.groups) == 1
        universe = self.groups[0]
        queries = self.terms if filters is None else _terms(len(self.columns)//2, filters)
        for terms in queries:
            indices = iter(terms)
            selected = self.columns[next(indices)] if terms else universe
            for index in indices:
                selected &= self.columns[index]
                if not selected:
                    break
            if unit:
                count = selected.bit_count()
                result.append((count, count*self.constant))
                continue
            row = []
            for group in self.groups:
                subset = selected if group is universe else selected & group
                count = subset.bit_count()
                total = count * self.constant
                if subset:
                    for plane, factor in self.variable:
                        total += (subset & plane).bit_count() * factor
                row.extend((count, total))
            result.append(tuple(row))
        return result

    def native(self, path):
        """Bind a trusted local build of bitgroups.cpp to this fixed panel."""
        return _Native(self, path)


_Word = ct.c_uint64
_Pointer = ct.POINTER(_Word)


class _Layout(ct.Structure):
    _fields_ = [(k, ct.c_size_t) for k in ("words", "queries", "groups", "planes")]
    _fields_ += [("constant", _Word)]
    _fields_ += [(k, _Pointer) for k in ("columns", "terms", "offset", "group",
                                         "plane", "scale")]


def _pack(masks, words):
    data = array("Q")
    for m in masks:
        data.frombytes(m.to_bytes(8 * words, "little"))
    if sys.byteorder != "little":
        data.byteswap()
    return data


def _ref(data):
    return (_Word * len(data)).from_buffer(data)


def _flatten(queries):
    ids = array("Q")
    starts = array("Q", [0])
    for terms in queries:
        ids.extend(terms)
        starts.append(len(ids))
    return ids, starts


class _Native:
    def __init__(self, panel, path):
        total = panel.constant * panel.n
        total += sum(p.bit_count() * f for p, f in panel.variable)
        if total >= 1 << 64:
            raise OverflowError("total weight exceeds uint64, use Panel.python()")
        if array("Q").itemsize != 8:
            raise RuntimeError("native mode needs 8-byte array('Q') elements")
        self._lib = ct.CDLL(str(Path(path).absolute()))
        self._run = self._lib.bitgroups_block_v1_run
        self._run.argtypes = [ct.POINTER(_Layout), _Pointer]
        self._run.restype = None
        words = (panel.n + 63) // 64
        ids, starts = _flatten(panel.terms)
        if ids and max(ids) >= len(panel.columns):
            raise ValueError("invalid compiled column index")
        self._size = len(panel.columns)//2
        planes = len(panel.variable)
        self._data = (
            _pack(panel.columns, words), ids, starts, _pack(panel.groups, words),
            _pack((p for p, _ in panel.variable), words),
            array("Q", (f for _, f in panel.variable)),
        )
        self._layout = _Layout(words, len(panel.terms), len(panel.groups), planes,
                               panel.constant, *map(_ref, self._data))
        self.buffer_bytes = 8 * sum(map(len, self._data))

    @property
    def width(self):
        return 2 * self._layout.groups

    @property
    def count(self):
        return self._layout.queries

    def flat(self, filters=None):
        """A fresh row-major array of unsigned 64-bit counts and sums."""
        layout = self._layout
        if filters is not None:
            queries = _terms(self._size, filters)
            ids, starts = _flatten(queries)
            layout = _Layout.from_buffer_copy(layout)
            layout.queries = len(queries)
            layout.terms, layout.offset = _ref(ids), _ref(starts)
        output = array("Q", [0]) * (layout.queries * self.width)
        self._run(ct.byref(layout), _ref(output))
        return output

    def run(self, filters=None):
        """Return one tuple per filter, with the same layout as Panel.python."""
        data = iter(self.flat(filters))
        return list(zip(*([data] * self.width)))
