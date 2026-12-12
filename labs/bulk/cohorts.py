"""Exact filtering and scoring over bit planes. Record i occupies bit i."""
from __future__ import annotations

from array import array
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from functools import lru_cache
import sys
from typing import NamedTuple


def _integer(x: int) -> int:
    if type(x) is not int:
        raise TypeError("expected an integer")
    return x


def _check(mask: int, n: int) -> int:
    if _integer(mask) < 0 or mask.bit_length() > n:
        raise ValueError("mask outside record range")
    return mask


def _mask(indices: Iterable[int], n: int) -> int:
    data = bytearray((n + 7) // 8)
    for i in indices:
        data[i >> 3] |= 1 << (i & 7)
    return int.from_bytes(data, "little")


def _posting(item, n):
    if type(item) is int:
        return item
    if len(item) <= 4:
        return sum(1 << i for i in item)
    return _mask(item, n)


def positions(mask: int):
    """Yield selected row indices, lowest first. Intended for sparse outputs."""
    if _integer(mask) < 0:
        raise ValueError("negative mask")
    while mask:
        yield (mask & -mask).bit_length() - 1
        mask &= mask - 1


@lru_cache(maxsize=3)
def _swaps(blocks: int):
    # Within each 8 by 8 bit square, swap one row and column index bit.
    pairs = ((7, 0x00AA00AA00AA00AA),
             (14, 0x0000CCCC0000CCCC),
             (28, 0x00000000F0F0F0F0))
    return tuple((s, int.from_bytes(m.to_bytes(8, "little") * blocks, "little"))
                 for s, m in pairs)


def _transpose(data: bytes) -> tuple[int, ...]:
    """Turn n byte-sized integers into eight little-endian bit planes."""
    blocks = (len(data) + 7) // 8
    x = int.from_bytes(data, "little")
    for shift, mask in _swaps(blocks):
        diff = (x ^ (x >> shift)) & mask
        x ^= diff ^ (diff << shift)
    transposed = x.to_bytes(8 * blocks, "little")
    return tuple(int.from_bytes(transposed[k::8], "little") for k in range(8))


def _planes(values: list[int]) -> tuple[int, ...]:
    width = max(values, default=0).bit_length()
    if not width:
        return ()
    if width <= 8:
        return _transpose(bytes(values))[:width]
    size = (width + 7) // 8
    code = "H" if size == 2 else "I" if size <= 4 else "Q"
    if size <= array(code).itemsize:
        packed = array(code, values)
        if sys.byteorder != "little":
            packed.byteswap()
        data, stride = packed.tobytes(), packed.itemsize
    else:
        data = b"".join(v.to_bytes(size, "little") for v in values)
        stride = size
    return tuple(p for i in range(size) for p in _transpose(data[i::stride]))[:width]


def _ge(planes: Sequence[int], k: int, known: int) -> int:
    """Parallel unsigned >= constant. The empty low suffix equals zero."""
    if k <= 0:
        return known
    if k.bit_length() > len(planes):
        return 0
    out = known
    for p in planes:
        out = out & p if k & 1 else out | p
        k >>= 1
    return out


def _sum_planes(masks: Iterable[int]) -> tuple[int, ...]:
    # A full adder turns three bits of weight 2^j into one of weight
    # 2^j and one of weight 2^(j+1). Do this at every row in parallel.
    column = list(masks)
    result = []
    while column:
        carry = []
        while len(column) >= 3:
            a, b, c = column.pop(), column.pop(), column.pop()
            half = a ^ b
            column.append(half ^ c)
            carry.append((a & b) | (half & c))
        if len(column) == 2:
            a, b = column
            result.append(a ^ b)
            carry.append(a & b)
        else:
            result.append(column[0])
        column = carry
    return tuple(result)


@dataclass(frozen=True, slots=True)
class Numbers:
    """An exact signed integer column, possibly with missing values."""
    n: int
    known: int
    origin: int
    planes: tuple[int, ...]

    def __post_init__(self):
        if _integer(self.n) < 0:
            raise ValueError("negative row count")
        _integer(self.origin)
        _check(self.known, self.n)
        for plane in self.planes:
            if _check(plane, self.n) & ~self.known:
                raise ValueError("unknown value has a set bit")

    @classmethod
    def from_values(cls, values: Iterable[int | None]) -> Numbers:
        data = list(values)
        low = 0
        complete = True
        for x in data:
            if x is None:
                complete = False
            else:
                low = min(low, _integer(x))
        n = len(data)
        known = (1 << n) - 1 if complete else _mask(
            (i for i, x in enumerate(data) if x is not None), n)
        unsigned = data if complete and not low else [
            0 if x is None else x - low for x in data]
        return cls(n, known, low, _planes(unsigned))

    def ge(self, lower: int) -> int:
        return _ge(self.planes, _integer(lower) - self.origin, self.known)

    def between(self, low: int | None = None, high: int | None = None) -> int:
        """Inclusive ends. An omitted bound still requires a known value."""
        keep = self.known if low is None else self.ge(low)
        return keep if high is None else keep & ~self.ge(_integer(high) + 1)

    def total(self, mask: int) -> int:
        """Sum known values under mask. Missing values contribute nothing."""
        _check(mask, self.n)
        return self.origin * (mask & self.known).bit_count() + sum(
            (mask & p).bit_count() << bit for bit, p in enumerate(self.planes))


@dataclass(frozen=True, slots=True)
class Vote:
    """Two disjoint truth masks. Every other row has unknown truth."""
    n: int
    yes: int
    no: int

    def __post_init__(self):
        if _integer(self.n) < 0:
            raise ValueError("negative row count")
        if _check(self.yes, self.n) & _check(self.no, self.n):
            raise ValueError("yes and no overlap")

    @property
    def unknown(self) -> int:
        return ((1 << self.n) - 1) ^ (self.yes | self.no)

    def __invert__(self) -> Vote:
        return Vote(self.n, self.no, self.yes)

    def __and__(self, other: Vote) -> Vote:
        if self.n != other.n:
            raise ValueError("unequal column sizes")
        return Vote(self.n, self.yes & other.yes, self.no | other.no)

    def __or__(self, other: Vote) -> Vote:
        if self.n != other.n:
            raise ValueError("unequal column sizes")
        return Vote(self.n, self.yes | other.yes, self.no & other.no)


class Ballot:
    """Reuse summed Boolean columns for any number of threshold tests."""
    def __init__(self, votes: Iterable[Vote]):
        votes = tuple(votes)
        if not votes or any(v.n != votes[0].n for v in votes):
            raise ValueError("need nonempty columns of equal length")
        self.n, self.width = votes[0].n, len(votes)
        self.yes = _sum_planes(v.yes for v in votes)
        self.no = _sum_planes(v.no for v in votes)

    def at_least(self, k: int) -> Vote:
        k = _integer(k)
        universe = (1 << self.n) - 1
        return Vote(self.n, _ge(self.yes, k, universe),
                    _ge(self.no, self.width - k + 1, universe))


class Tally(NamedTuple):
    yes: int
    no: int
    unknown: int


class Report(NamedTuple):
    rows: Tally
    weight: Tally

    def as_dict(self):
        return {"rows": self.rows._asdict(), "weight": self.weight._asdict()}


def _key(value):
    # Python bool compares equal to the integers 0 and 1. In a categorical
    # field they are distinct values and must get distinct postings.
    if value is not None and type(value) not in (int, bool, str):
        raise TypeError("categories must be strings, integers, booleans or null")
    return type(value), value


def _names(seq: Iterable[str]) -> tuple[str, ...]:
    if isinstance(seq, str):
        raise TypeError("supply a sequence of field names")
    names = tuple(seq)
    if not all(type(x) is str and x for x in names) or len(set(names)) != len(names):
        raise ValueError("field names must be unique nonempty strings")
    return names


def _columns(rows, names):
    """Return a row count and a reader for the requested columns."""
    # Plain lists and tuples already hold all records. Gather references
    # for just one column at a time without copying any row mappings.
    if type(rows) in (list, tuple):
        if not all(isinstance(row, Mapping) for row in rows):
            raise TypeError("each row must be a mapping")

        def read(name):
            return [row.get(name) for row in rows]

        return len(rows), read

    # An iterator can refill a mapping or its backing store on each step.
    # Capture just the requested values before advancing to the next row.
    data = {name: [] for name in names}
    n = 0
    for n, row in enumerate(rows, 1):
        if not isinstance(row, Mapping):
            raise TypeError("each row must be a mapping")
        for name, values in data.items():
            values.append(row.get(name))
    return n, data.__getitem__


class Bulk:
    """Index reusable categories, numeric ranges, and optional Boolean tests."""
    @classmethod
    def from_rows(cls, rows: Iterable[Mapping], *, fields=(), metrics=(),
                  numbers=(), weight: str | None = None) -> Bulk:
        fields, metrics = _names(fields), _names(metrics)
        numeric = list(_names(numbers))
        if weight is not None:
            _names([weight])
            if weight not in numeric:
                numeric.append(weight)
        n, read = _columns(rows, (*fields, *metrics, *numeric))
        self = cls()
        self.n = n
        self.universe = (1 << n) - 1
        self._fields, self._metrics, self._numbers = {}, {}, {}
        for name in fields:
            postings = {}
            for i, value in enumerate(read(name)):
                postings.setdefault(_key(value), []).append(i)
            # Keep rare keys sparse to avoid one full-length vector per ID.
            self._fields[name] = {
                key: tuple(ids) if len(ids) * 256 < n else _mask(ids, n)
                for key, ids in postings.items()
            }
        for name in metrics:
            yes, no = bytearray((n + 7) // 8), bytearray((n + 7) // 8)
            for i, x in enumerate(read(name)):
                if x is None:
                    continue
                if type(x) is not bool:
                    raise TypeError(f"{name} must be Boolean or null at row {i}")
                (yes if x else no)[i >> 3] |= 1 << (i & 7)
            self._metrics[name] = Vote(n, int.from_bytes(yes, "little"),
                                      int.from_bytes(no, "little"))
        for name in numeric:
            self._numbers[name] = Numbers.from_values(read(name))
        if weight is None:
            self.weight_planes = (self.universe,)
        else:
            col = self._numbers[weight]
            if col.known != self.universe or col.origin < 0:
                raise ValueError("every weight must be a nonnegative integer")
            self.weight_planes = col.planes
        self._weighted = tuple((bit, p) for bit, p in enumerate(self.weight_planes) if p)
        return self

    def metric(self, name: str) -> Vote:
        return self._metrics[name]

    def number(self, name: str) -> Numbers:
        return self._numbers[name]

    def match(self, name: str, value) -> int:
        item = self._fields[name].get(_key(value), 0)
        return _posting(item, self.n)

    def select(self, where=None, *, exclude=None, ranges=None) -> int:
        """Match all fields, none of the exclusions, and all numeric intervals."""
        def options(name, values):
            if isinstance(values, (list, tuple)):
                mask = 0
                for value in values:
                    mask |= self.match(name, value)
                if not values and name not in self._fields:
                    raise KeyError(name)
                return mask
            return self.match(name, values)

        keep = self.universe
        for name, accepted in ({} if where is None else where).items():
            keep &= options(name, accepted)
        for name, denied in ({} if exclude is None else exclude).items():
            keep &= ~options(name, denied)
        for name, bounds in ({} if ranges is None else ranges).items():
            low, high = bounds
            keep &= self.number(name).between(low, high)
        return keep

    def summarize_many(self, votes: Mapping[str, Vote],
                       cohorts: Mapping[str, int]) -> dict[str, dict[str, Report]]:
        """Report row counts and weight sums for every cohort and vote."""
        rules = []
        for name, v in votes.items():
            if v.n != self.n:
                raise ValueError("vote has the wrong row count")
            rules.append((name, v.yes, v.no, (v.yes | v.no) == self.universe))
        unit = self.weight_planes == (self.universe,)
        output = {}
        for cohort, group in cohorts.items():
            total = _check(group, self.n).bit_count()
            if not unit:
                projected = [(b, p & group) for b, p in self._weighted]
                mass = sum(p.bit_count() << b for b, p in projected)
            result = output[cohort] = {}
            for name, yes, no, complete in rules:
                good = (group & yes).bit_count()
                bad = total - good if complete else (group & no).bit_count()
                counts = Tally(good, bad, total - good - bad)
                if unit:
                    weighted = counts
                else:
                    y = sum((yes & p).bit_count() << b for b, p in projected)
                    z = mass - y if complete else sum((no & p).bit_count() << b
                                                      for b, p in projected)
                    weighted = Tally(y, z, mass - y - z)
                result[name] = Report(counts, weighted)
        return output

    def summarize(self, vote: Vote, mask: int | None = None) -> Report:
        group = self.universe if mask is None else mask
        return self.summarize_many({"rule": vote}, {"group": group})["group"]["rule"]
