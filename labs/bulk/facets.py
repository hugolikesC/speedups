"""Exact weighted totals for every wildcard pattern over a few Boolean fields."""
from __future__ import annotations

from array import array
from collections.abc import Mapping
import sys
from typing import NamedTuple

if __package__:
    from .cohorts import _check, _integer, _names, Tally, Report
else:
    from cohorts import _check, _integer, _names, Tally, Report


class Amount(NamedTuple):
    rows: int
    weight: int


def _codes(width):
    # Binary membership mask to base-three place values.
    out = [0]
    factor = 1
    for _ in range(width):
        out += [v + factor for v in out]
        factor *= 3
    return out


def _size(width, max_cells):
    if _integer(width) < 0 or _integer(max_cells) < 1:
        raise ValueError("invalid dimensions")
    if width > max_cells.bit_length() or 3 ** width > max_cells:
        raise ValueError("full wildcard table exceeds max_cells")
    return 3 ** width


def _encode(values, size):
    tag = {1: "B", 2: "H", 4: "I", 8: "Q"}.get(size)
    if tag and array(tag).itemsize == size:
        data = array(tag, values)
        if sys.byteorder != "little":
            data.byteswap()
        return int.from_bytes(data.tobytes(), "little")
    return int.from_bytes(b"".join(v.to_bytes(size, "little") for v in values), "little")


def _decode(value, length, size):
    payload = value.to_bytes(length * size, "little")
    tag = {1: "B", 2: "H", 4: "I", 8: "Q"}.get(size)
    if tag and array(tag).itemsize == size:
        data = array(tag)
        data.frombytes(payload)
        if sys.byteorder != "little":
            data.byteswap()
        return data
    return tuple(int.from_bytes(payload[i:i+size], "little")
                 for i in range(0, len(payload), size))


def _stride_bytes(bits):
    """Round small lanes to a native array width for inexpensive conversion."""
    size = max(1, (bits + 7) // 8)
    return 1 << (size - 1).bit_length() if size <= 8 else size


def _marginalize(histogram, width, size):
    """Add trits 1 and 2 into trit 0, in every independent lane at once."""
    length = len(histogram)
    data = _encode(histogram, size)
    stride = size
    for _ in range(width):
        unit = b"\xff" * stride + bytes(2 * stride)
        wildcard = int.from_bytes(unit * (length * size // (3 * stride)), "little")
        shifted = data >> (8 * stride)
        # Even lanes outside the retained wildcard positions combine
        # disjoint trits on this still-exact axis. They cannot overflow.
        data += (shifted + (shifted >> (8 * stride))) & wildcard
        stride *= 3
    return _decode(data, length, size)


class Facets:
    """An exact data cube for wildcard, required-false and required-true.

    Unknown and absent values satisfy wildcard only. The table has 3**d
    entries. The default size guard permits up to ten fields. Raise it
    explicitly only if the full exponential index is appropriate.
    """
    def __init__(self, rows, *, fields, weight=None, max_cells=59049):
        names = _names(fields)
        if weight is not None:
            _names([weight])
        size = _size(len(names), max_cells)
        raw = [0] * size
        weights = [0] * size
        for row in rows:
            if not isinstance(row, Mapping):
                raise TypeError("each row must be a mapping")
            x = 0
            for name in reversed(names):
                value = row.get(name)
                if value is not None and type(value) is not bool:
                    raise TypeError(f"{name} must be Boolean or null")
                x = 3 * x + (0 if value is None else 2 if value else 1)
            w = 1 if weight is None else _integer(row.get(weight))
            if w < 0:
                raise ValueError("weight must be nonnegative")
            raw[x] += 1
            weights[x] += w
        self._build(names, raw, weights)

    @classmethod
    def from_codes(cls, fields, triples, *, max_cells=59049):
        """Triples are (true_mask, false_mask, weight), one per record."""
        names = _names(fields)
        width = len(names)
        size = _size(width, max_cells)
        table = _codes(width)
        raw, weights = [0] * size, [0] * size
        for yes, no, mass in triples:
            if _check(yes, width) & _check(no, width):
                raise ValueError("disjoint true and false masks required")
            if _integer(mass) < 0:
                raise ValueError("weight must be nonnegative")
            code = 2 * table[yes] + table[no]
            raw[code] += 1
            weights[code] += mass
        obj = cls.__new__(cls)
        obj._build(names, raw, weights)
        return obj

    @classmethod
    def from_histogram(cls, fields, bins, *, max_cells=59049):
        """Each exact bin is a (row count, weight sum) pair in trit order.

        Input digit 0 means unknown, 1 false, 2 true. The first field
        is least significant. Supply zero pairs for unused bins.
        """
        names = _names(fields)
        size = _size(len(names), max_cells)
        counts, sums = [], []
        for n, w in bins:
            if len(counts) >= size:
                raise ValueError("too many bins")
            if _integer(n) < 0 or _integer(w) < 0 or (not n and w):
                raise ValueError("invalid bin counts")
            counts.append(n)
            sums.append(w)
        if len(counts) != size:
            raise ValueError("missing bins")
        obj = cls.__new__(cls)
        obj._build(names, counts, sums)
        return obj

    def _build(self, names, counts, sums):
        self.names = names
        self.width = len(names)
        self.bits = {name: 1 << i for i, name in enumerate(names)}
        self._code = _codes(self.width)
        self._shift = max(1, sum(counts).bit_length())
        self._low = (1 << self._shift) - 1
        self.stride = _stride_bytes(self._shift + sum(sums).bit_length())
        cells = [count | (w << self._shift) for count, w in zip(counts, sums)]
        self._values = _marginalize(cells, self.width, self.stride)

    def _index(self, yes, no):
        if _check(yes, self.width) & _check(no, self.width):
            raise ValueError("conflicting requirements")
        return 2 * self._code[yes] + self._code[no]

    def _get(self, idx):
        lane = self._values[idx]
        return Amount(lane & self._low, lane >> self._shift)

    def query(self, yes=0, no=0) -> Amount:
        """Match every set bit in yes and no with true and false respectively."""
        return self._get(self._index(yes, no))

    def where(self, predicates: Mapping[str, bool]) -> Amount:
        yes = no = 0
        for name, v in predicates.items():
            if v is True:
                yes |= self.bits[name]
            elif v is False:
                no |= self.bits[name]
            else:
                raise TypeError("a predicate must be True or False")
        return self.query(yes, no)

    def split(self, column, yes=0, no=0) -> Report:
        """Break down one selected cohort by another field, preserving nulls."""
        bit = self.bits[column]
        total = self.query(yes, no)
        nil = Amount(0, 0)
        good = nil if no & bit else self.query(yes | bit, no)
        bad = nil if yes & bit else self.query(yes, no | bit)
        return Report(Tally(good.rows, bad.rows, total.rows - good.rows - bad.rows),
                      Tally(good.weight, bad.weight, total.weight - good.weight - bad.weight))

    def all(self):
        """Iterate in base-three order. Digit 0 is wildcard, 1 false and 2 true."""
        for lane in self._values:
            yield Amount(lane & self._low, lane >> self._shift)
