"""Reusable ordered filters for immutable, prevalidated mapping rows.

Each field and all of its comparison operands share one exact type (bool, int
or str). Only integer fields admit ordering. The caller owns schema validation.
"""

from bisect import bisect_left
from collections import defaultdict
from dataclasses import dataclass
from itertools import islice
import operator
from sys import hash_info

if __package__:
    from .value_index import ValueIndex
else:
    from value_index import ValueIndex


_HASH_BITS = hash_info.modulus.bit_length()
_CHAIN_LIMIT = 16


def _key(value):
    # Integer hashes repeat modulo a fixed prime. Lossless signed bytes use
    # Python's bytes hash for large integers, including multiples of that prime.
    # Bytes are outside the field types. All keys still compare by exact value.
    if type(value) is int and value.bit_length() >= _HASH_BITS:
        return value.to_bytes((value.bit_length() + 8) // 8, 'little', signed=True)
    return value


def _postings(rows, ids, field):
    groups = defaultdict(list)
    # Field types are uniform. Keep the common loop to one direct lookup.
    if rows and type(rows[0][field]) is int:
        for i in ids:
            value = rows[i][field]
            if value.bit_length() >= _HASH_BITS:
                value = _key(value)
            groups[value].append(i)
    else:
        for i in ids:
            groups[rows[i][field]].append(i)
    return {key: tuple(indices) for key, indices in groups.items()}


def _eq(rows, ids, field, value):
    return (i for i in ids if rows[i][field] == value)


def _ne(rows, ids, field, value):
    return (i for i in ids if rows[i][field] != value)


def _lt(rows, ids, field, value):
    return (i for i in ids if rows[i][field] < value)


def _le(rows, ids, field, value):
    return (i for i in ids if rows[i][field] <= value)


def _gt(rows, ids, field, value):
    return (i for i in ids if rows[i][field] > value)


def _ge(rows, ids, field, value):
    return (i for i in ids if rows[i][field] >= value)


_SELECT = {'eq': _eq, 'ne': _ne, 'lt': _lt, 'le': _le, 'gt': _gt, 'ge': _ge}
_COMPARE = {'eq': operator.eq, 'ne': operator.ne, 'lt': operator.lt,
            'le': operator.le, 'gt': operator.gt, 'ge': operator.ge}


def _many(rows, ids, steps):
    # Long AND lists use a flat loop instead of nesting one iterator per clause.
    for i in ids:
        row = rows[i]
        for compare, field, value in steps:
            if not compare(row[field], value):
                break
        else:
            yield i


@dataclass(frozen=True, slots=True, eq=False, repr=False)
class FilterPlan:
    """An immutable snapshot query. Execution is lazy and has no shared cursor."""

    _rows: tuple
    _ids: tuple | range
    _lo: int
    _hi: int
    _steps: tuple

    def count(self):
        """Count matches without collecting the selected positions."""
        if not self._steps:
            return self._hi - self._lo
        return sum(1 for _ in self.iter_match())

    def contiguous_span(self):
        """Return a proved half-open row interval, or None without scanning."""
        count = self._hi - self._lo
        if not count:
            return 0, 0
        if self._steps:
            return None
        # All sources contain strictly increasing, distinct input positions.
        start = self._ids[self._lo]
        stop = self._ids[self._hi-1] + 1
        return (start, stop) if stop - start == count else None

    def iter_match(self):
        """Iterate over matching input positions in increasing order."""
        if self._lo == 0 and self._hi == len(self._ids):
            stream = iter(self._ids)
        elif isinstance(self._ids, range):
            stream = iter(range(self._lo, self._hi))
        else:
            # Jump straight to a window within a posting without copying or
            # consuming the preceding elements of the tuple.
            stream = map(self._ids.__getitem__, range(self._lo, self._hi))
        if len(self._steps) > _CHAIN_LIMIT:
            return _many(self._rows, stream, self._steps)
        for select, field, value in self._steps:
            stream = select(self._rows, stream, field, value)
        return stream

    def match(self, limit=None):
        """Return a tuple of up to limit matches, or all when omitted."""
        if limit == 0:
            return ()
        if not self._steps:
            end = self._hi if limit is None else min(self._hi, self._lo + limit)
            return tuple(self._ids[self._lo:end])
        stream = self.iter_match()
        if limit is None or limit >= self._hi - self._lo:
            return tuple(stream)
        return tuple(islice(stream, limit))


class RowFilter:
    """Optional equality and integer range indexes on an immutable snapshot."""

    __slots__ = ('_rows', '_all', '_index', '_ranges')

    def __init__(self, rows, indexed=(), ranged=()):
        self._rows = rows
        fields = dict.fromkeys(indexed)
        indices = range(len(rows))
        # Share the same integer objects across all postings. With no indexes,
        # construction takes constant space regardless of the number of rows.
        self._all = tuple(indices) if fields else indices
        self._index = {f: _postings(rows, self._all, f) for f in fields}
        self._ranges = {f: ValueIndex(rows, f) for f in dict.fromkeys(ranged)}

    def _range_source(self, residual, start, stop, competing, limit):
        """Intersect bounds per column and consider at most one sparse sort."""
        bands = {}
        for field, op, value in residual:
            if op == 'ne' or field not in self._ranges:
                continue
            lower, upper = bands.get(field, (None, None))
            if op in ('eq', 'ge', 'gt'):
                bound = value + 1 if op == 'gt' else value
                lower = bound if lower is None else max(bound, lower)
            if op in ('eq', 'le', 'lt'):
                bound = value if op == 'lt' else value + 1
                upper = bound if upper is None else min(bound, upper)
            bands[field] = lower, upper

        if not bands:
            return None, residual
        covered = set()
        best = None
        size = len(self._rows)
        for field, bounds in bands.items():
            index = self._ranges[field]
            if start == 0 and stop == len(self._rows):
                ranks = index.selective_bounds(*bounds, competing)
                if ranks is None:
                    continue
            else:
                # A tied global bucket can be sparse in a row interval.
                ranks = index.bounds(*bounds)
            left, right = ranks
            if left == right:
                return (), []
            if right - left == len(self._rows):
                covered.add(field)
            elif right - left < size:
                size = right - left
                best = field, (left, right)

        posting = None
        if best is not None:
            field, ranks = best
            posting = self._ranges[field].posting(
                ranks, start, stop, competing=competing, limit=limit)
            if posting is not None:
                covered.add(field)
        if covered:
            residual = [c for c in residual if c[1] == 'ne' or c[0] not in covered]
        return posting, residual

    def compile(self, where, start=0, stop=None, *, limit=None):
        """Plan an AND query restricted to the input interval [start, stop).

        Bounds have already been checked against len(rows). A reversed
        interval is empty. Planning reads only index metadata and, optionally,
        sparse postings. The limit hint never truncates the resulting plan.
        """
        n = len(self._rows)
        if stop is None:
            stop = n
        if start >= stop:
            return FilterPlan(self._rows, (), 0, 0, ())

        ids, lo, hi = self._all, start, stop
        source = None
        residual = []
        for clause in where:
            field, op, value = clause
            groups = self._index.get(field)
            if groups is None or op not in ('eq', 'ne'):
                residual.append(clause)
                continue
            posting = groups.get(_key(value))
            if op == 'ne':
                if posting is None:
                    continue
                if len(groups) == 1:
                    return FilterPlan(self._rows, (), 0, 0, ())
                if len(groups) > 2:
                    residual.append(clause)
                    continue
                # Binary columns also supply a single posting for inequality.
                first, second = groups.values()
                posting = second if first is posting else first
            elif posting is None:
                return FilterPlan(self._rows, (), 0, 0, ())

            left = bisect_left(posting, start) if start else 0
            right = bisect_left(posting, stop, left) if stop < n else len(posting)
            if left == right:
                return FilterPlan(self._rows, (), 0, 0, ())
            if right - left == stop - start:
                continue  # Tautology throughout the requested interval.
            if right - left < hi - lo:
                if source is not None:
                    residual.append(source)
                ids, lo, hi, source = posting, left, right, clause
            else:
                residual.append(clause)

        if self._ranges and residual:
            posting, residual = self._range_source(residual, start, stop, hi-lo, limit)
            if posting is not None:
                if not posting:
                    return FilterPlan(self._rows, (), 0, 0, ())
                # A range replacing the source no longer implies its equality.
                if source is not None:
                    residual.insert(0, source)
                ids, lo, hi = posting, 0, len(posting)

        ops = _COMPARE if len(residual) > _CHAIN_LIMIT else _SELECT
        steps = tuple((ops[op], field, value) for field, op, value in residual)
        return FilterPlan(self._rows, ids, lo, hi, steps)

    def iter_match(self, where):
        """Stream matching input positions for a one-off query."""
        return self.compile(where).iter_match()

    def match(self, where, limit=None):
        """Run a one-off query, avoiding plan allocation for a single lookup."""
        if limit == 0:
            return ()
        if not where:
            return tuple(self._all[:limit])
        if len(where) == 1:
            field, op, value = where[0]
            if op == 'eq':
                groups = self._index.get(field)
                if groups is not None:
                    return groups.get(_key(value), ())[:limit]
        return self.compile(where, limit=limit).match(limit)
