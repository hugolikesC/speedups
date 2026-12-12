"""Compile exact filters and grouped sums over a static, ordered table."""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from itertools import islice
from types import MappingProxyType
from typing import Iterable, Iterator, Mapping

if __package__:
    from .bitcounts import BitCounts
    from .grouping import aggregate
    from .range_group import RangeGroups
    from .rowfilter import FilterPlan as MatchPlan, RowFilter
else:
    from bitcounts import BitCounts
    from grouping import aggregate
    from range_group import RangeGroups
    from rowfilter import FilterPlan as MatchPlan, RowFilter


Scalar = bool | int | str
Rows = tuple[Mapping[str, Scalar], ...]
Record = dict[str, Scalar]


def _columns(names, schema) -> tuple[str, ...]:
    if (
        type(names) not in (list, tuple)
        or not all(type(name) is str and name in schema for name in names)
        or len(set(names)) != len(names)
    ):
        raise ValueError("Expected distinct known columns")
    return tuple(names)


def _group_fields(key, value, schema):
    if type(key) is not str or key not in schema:
        raise ValueError("Expected a grouping column")
    if value is not None and (type(value) is not str or schema.get(value) is not int):
        raise ValueError("Expected an integer sum column or None")
    return key, value


def _bound(limit, size):
    if limit is None:
        return size
    if type(limit) is not int or limit < 0:
        raise ValueError("Expected a nonnegative integer limit or None")
    return min(limit, size)


def _snapshot(rows, schema) -> Rows:
    if isinstance(rows, (str, bytes, bytearray, dict, MappingProxyType)):
        raise ValueError("Expected an iterable of row dicts")
    width = len(schema)
    lookup = schema.get
    snapshot = []
    for row in rows:
        if type(row) is not dict:
            raise ValueError("Expected a dict row")
        copied = row.copy()
        if len(copied) != width:
            raise ValueError("Incorrect row width")
        # Distinct dict keys, correct width and known exact types together
        # prove all expected fields occur. No separate set comparison needed.
        for name, value in copied.items():
            if type(name) is not str or lookup(name) is not type(value):
                raise ValueError("Row does not match the declared schema")
        snapshot.append(MappingProxyType(copied))
    return tuple(snapshot)


@dataclass(frozen=True, slots=True, repr=False, eq=False)
class FilterPlan:
    """A snapshot-bound projection. Each run starts a new ordered traversal."""

    _rows: Rows
    _matches: MatchPlan
    _select: tuple[str, ...]
    _limit: int

    def iter_rows(self) -> Iterator[Record]:
        indices = islice(self._matches.iter_match(), self._limit)
        rows, names = self._rows, self._select
        # Avoid a nested comprehension for common narrow projections.
        if len(names) == 1:
            name = names[0]
            for i in indices:
                yield {name: rows[i][name]}
        elif len(names) == 2:
            a, b = names
            for i in indices:
                row = rows[i]
                yield {a: row[a], b: row[b]}
        else:
            for i in indices:
                row = rows[i]
                yield {name: row[name] for name in names}

    def execute(self) -> list[Record]:
        return list(self.iter_rows())


@dataclass(frozen=True, slots=True, repr=False, eq=False)
class GroupPlan:
    """An exact group plan using a prepared window or an ordered scan."""

    _rows: Rows | None
    _matches: MatchPlan | None
    _key: str
    _value: str | None
    _max_groups: int
    _window: RangeGroups | None
    _start: int
    _stop: int

    @property
    def uses_window_index(self) -> bool:
        """The window index can also answer count-only requests."""
        return self._window is not None

    def execute(self) -> list[Record]:
        if self._window is not None:
            return self._window.aggregate(
                self._start, self._stop, self._max_groups, count_only=self._value is None
            )
        assert self._matches is not None and self._rows is not None
        return aggregate(
            self._rows, self._matches.iter_match(), self._key, self._value, self._max_groups
        )


@dataclass(frozen=True, slots=True, repr=False, eq=False)
class CountPlan:
    """Count matches without projecting any rows."""

    _matches: MatchPlan | None
    _bits: BitCounts | None
    _conditions: tuple
    _start: int
    _stop: int

    @property
    def uses_bitmap(self) -> bool:
        return self._bits is not None

    def execute(self) -> int:
        if self._matches is not None:
            return self._matches.count()
        assert self._bits is not None
        result = self._bits.count(self._conditions, self._start, self._stop)
        assert result is not None
        return result


class Table:
    """An immutable copy of homogeneous typed columns in original row order.

    indexed selects columns for equality postings. Each monotone column
    must already be a nondecreasing integer sequence. ranged selects arbitrary
    integer columns for sparse value intervals. windows lists pairs
    (group_by, sum_field) to accelerate grouping over contiguous intervals.
    bitmap accelerates counts over small sets of categories.
    All indexes are optional. Query answers are independent of their use.
    """

    __slots__ = ("_schema", "_rows", "_filter", "_monotone", "_windows", "_bits")

    def __init__(
        self,
        rows: Iterable[Record],
        *,
        schema: dict[str, type],
        indexed=(),
        monotone=(),
        ranged=(),
        bitmap=(),
        windows=(),
    ):
        if type(schema) is not dict or not schema:
            raise ValueError("Expected a nonempty column schema")
        for name, kind in schema.items():
            if type(name) is not str or not name:
                raise ValueError("Expected nonempty string column names")
            if kind is not bool and kind is not int and kind is not str:
                raise ValueError("Expected int, str or bool columns")
        self._schema = MappingProxyType(schema.copy())
        indexed = _columns(indexed, self._schema)
        monotone = _columns(monotone, self._schema)
        ranged = _columns(ranged, self._schema)
        bitmap = _columns(bitmap, self._schema)
        if any(self._schema[name] is not int for name in monotone + ranged):
            raise ValueError("Only integer columns support range or monotone indexes")
        if type(windows) not in (list, tuple):
            raise ValueError("Expected a sequence of window definitions")
        definitions = []
        for pair in windows:
            if type(pair) not in (list, tuple) or len(pair) != 2:
                raise ValueError("Each window needs a key and a sum column or None")
            definitions.append(_group_fields(*pair, self._schema))
        if len(set(definitions)) != len(definitions):
            raise ValueError("Duplicate window definition")

        self._rows = _snapshot(rows, self._schema)
        self._monotone = {}
        for name in monotone:
            values = tuple(row[name] for row in self._rows)
            if any(values[i - 1] > values[i] for i in range(1, len(values))):
                raise ValueError("A monotone index requires nondecreasing input")
            self._monotone[name] = values
        self._bits = BitCounts(self._rows, bitmap) if bitmap else None
        self._filter = RowFilter(self._rows, indexed=indexed, ranged=ranged)
        self._windows = {}
        # A sum window already contains everything needed for counting.
        for key, value in sorted(definitions, key=lambda pair: pair[1] is None):
            if (key, value) not in self._windows:
                window = RangeGroups(self._rows, key, value)
                self._windows[key, value] = window
                self._windows.setdefault((key, None), window)

    def __len__(self) -> int:
        return len(self._rows)

    def _restrict(self, where):
        if type(where) not in (list, tuple):
            raise ValueError("Expected a list or tuple of conditions")
        start, stop = 0, len(self._rows)
        residual = []
        for clause in where:
            if type(clause) not in (list, tuple) or len(clause) != 3:
                raise ValueError("Expected (column, operator, operand)")
            name, op, value = clause
            if type(name) is not str or name not in self._schema:
                raise ValueError("Unknown condition column")
            kind = self._schema[name]
            if type(value) is not kind:
                raise ValueError("Operand does not have the column's exact type")
            if type(op) is not str or (
                op not in ("eq", "ne") and not (kind is int and op in ("gt", "ge", "lt", "le"))
            ):
                raise ValueError("Invalid comparison for this column")
            # Validate all clauses, including after an empty intersection.
            values = self._monotone.get(name)
            if values is None or op == "ne":
                residual.append((name, op, value))
            elif op == "gt":
                start = bisect_right(values, value, start, stop)
            elif op == "lt":
                stop = bisect_left(values, value, start, stop)
            else:
                if op in ("ge", "eq"):
                    start = bisect_left(values, value, start, stop)
                if op in ("le", "eq"):
                    stop = bisect_right(values, value, start, stop)
        return start, stop, tuple(residual)

    def prepare_filter(self, *, where=(), select=None, limit=None) -> FilterPlan:
        names = tuple(self._schema) if select is None else _columns(select, self._schema)
        if not names:
            raise ValueError("Projection must include a column")
        bound = _bound(limit, len(self))
        start, stop, residual = self._restrict(where)
        matches = self._filter.compile(residual, start, stop, limit=bound)
        return FilterPlan(self._rows, matches, names, bound)

    def filter(self, *, where=(), select=None, limit=None) -> list[Record]:
        return self.prepare_filter(where=where, select=select, limit=limit).execute()

    def prepare_count(self, *, where=()) -> CountPlan:
        start, stop, residual = self._restrict(where)
        if self._bits is not None and self._bits.supports(residual):
            return CountPlan(None, self._bits, residual, start, stop)
        matches = self._filter.compile(residual, start, stop)
        return CountPlan(matches, None, (), start, stop)

    def count(self, *, where=()) -> int:
        return self.prepare_count(where=where).execute()

    def prepare_group(
        self, group_by: str, sum_field: str | None = None, *, where=(), max_groups=None
    ) -> GroupPlan:
        key, value = _group_fields(group_by, sum_field, self._schema)
        bound = _bound(max_groups, len(self))
        start, stop, residual = self._restrict(where)
        window = self._windows.get((key, value))
        matches = None
        if window is None or residual:
            matches = self._filter.compile(residual, start, stop)
            if window is not None:
                # Even an equality posting can be one contiguous interval.
                # Prefix sums are safe only when every intervening row matches.
                span = matches.contiguous_span()
                if span is None:
                    window = None
                else:
                    start, stop = span
                    matches = None
        rows = self._rows if window is None else None
        return GroupPlan(rows, matches, key, value, bound, window, start, stop)

    def group(
        self, group_by: str, sum_field: str | None = None, *, where=(), max_groups=None
    ) -> list[Record]:
        return self.prepare_group(
            group_by, sum_field, where=where, max_groups=max_groups
        ).execute()
