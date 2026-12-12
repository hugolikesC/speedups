"""Exact agreement and macro-F1 after sparse edits to paired columns.

    >>> scores = IncrementalScores.from_columns(["red", "blue"], ["red", "red"])
    >>> scores.scores()
    (Fraction(1, 2), Fraction(1, 3))
    >>> scores.update(1, "blue", "blue")
    >>> scores.scores()
    (Fraction(1, 1), Fraction(1, 1))

Only equality and hashing are needed. Labels may be mixed types and never
need sorting. Use Python 3.10 or later.
"""

from collections import Counter
from collections.abc import Hashable, Iterable, Sequence
from fractions import Fraction
from itertools import compress
from math import gcd
from operator import eq

_Row = tuple[Hashable, Hashable]
_Counts = dict[Hashable, tuple[int, int]]
_Scores = tuple[Fraction, Fraction]
_ZERO = Fraction(0)


def _validate(label: Hashable) -> None:
    hash(label)
    if not label == label:
        raise ValueError("labels must equal themselves, use a sentinel for missing values")


def _count_pair(counts: _Counts, left: Hashable, right: Hashable, step: int) -> None:
    """Accumulate (total appearances, agreements) for one signed pair."""
    total, hits = counts.get(left, (0, 0))
    if left == right:
        counts[left] = (total + 2 * step, hits + step)
    else:
        counts[left] = (total + step, hits)
        total, hits = counts.get(right, (0, 0))
        counts[right] = (total + step, hits)


def _add_weight(weights: dict[int, int], total: int, delta: int) -> None:
    """Coalesce changes with equal denominators, cancelling reversals."""
    if delta:
        value = weights.get(total, 0) + delta
        if value:
            weights[total] = value
        else:
            del weights[total]


def _f1_change(weights: dict[int, int]) -> Fraction:
    """Accumulate signed terms over their LCM with one final reduction."""
    numerator, denominator = 0, 1
    for total, hits in weights.items():
        common = gcd(total, denominator)
        factor = total // common
        numerator = numerator * factor + hits * (denominator // common)
        denominator *= factor
    return Fraction(2 * numerator, denominator)


class IncrementalScores:
    """Keep stable row IDs and exact scores for two aligned columns.

    Input rows are (left, right) pairs with zero-based IDs in input order.
    IDs are plain Python integers. An unknown or retired ID raises KeyError.
    Other ID types, including bool, raise TypeError.

    Labels must be hashable with stable, reflexive equality. Standard Python
    key semantics apply, so True and 1 represent one class. None is a regular
    label. Unhashable labels raise TypeError. Non-reflexive labels such as
    floating-point NaN raise ValueError. Validate or normalize such values to
    a common sentinel before insertion if they should form one class.

    Each edit touches at most four classes. A score query processes only
    denominators with a net change since the previous query. Repeated queries
    reuse the cached pair. Exact rational arithmetic costs depend on operand
    size. Storage covers two snapshots of the original columns, live appends,
    deleted IDs, classes and pending denominator changes.
    """

    __slots__ = (
        "_left", "_right", "_removed", "_appended", "_next_id",
        "_counts", "_correct", "_pending", "_sum_f1", "_cache",
    )

    def __init__(self, rows: Iterable[_Row] = ()) -> None:
        left, right = [], []
        for a, b in rows:
            left.append(a)
            right.append(b)
        self._install(left, right)

    @classmethod
    def from_columns(
        cls, left: Iterable[Hashable], right: Iterable[Hashable]
    ) -> "IncrementalScores":
        """Snapshot two columns. Unequal lengths raise ValueError."""
        if isinstance(left, Sequence) and isinstance(right, Sequence):
            obj = cls.__new__(cls)
            obj._install(list(left), list(right))
            return obj
        return cls(zip(left, right, strict=True))

    def _install(self, left: list[Hashable], right: list[Hashable]) -> None:
        if len(left) != len(right):
            raise ValueError("column lengths differ")
        # Counter validates hashability. Check reflexivity once per class.
        totals = Counter(left)
        totals.update(right)
        matches = Counter(compress(left, map(eq, left, right)))
        counts: _Counts = {}
        pending: dict[int, int] = {}
        for label, total in totals.items():
            _validate(label)
            hits = matches.get(label, 0)
            counts[label] = (total, hits)
            _add_weight(pending, total, hits)
        self._left, self._right = left, right
        self._removed: set[int] = set()
        self._appended: dict[int, _Row] = {}
        self._next_id = len(left)
        self._counts = counts
        self._correct = sum(matches.values())
        self._pending = pending
        self._sum_f1 = _ZERO
        self._cache: _Scores | None = None

    def __len__(self) -> int:
        return len(self._left) - len(self._removed) + len(self._appended)

    def _lookup(self, row_id: int) -> _Row:
        if type(row_id) is not int:
            raise TypeError("row ID must be a plain integer")
        if 0 <= row_id < len(self._left):
            if row_id in self._removed:
                raise KeyError(row_id)
            return self._left[row_id], self._right[row_id]
        return self._appended[row_id]

    def _write(self, row_id: int, row: _Row) -> None:
        if row_id < len(self._left):
            self._left[row_id], self._right[row_id] = row
        else:
            self._appended[row_id] = row

    def _edit(self, old: _Row | None, new: _Row | None) -> None:
        # Resolve the inputs and all affected classes before committing changes.
        delta: _Counts = {}
        if new is not None:
            _validate(new[0])
            _validate(new[1])
        if old is not None:
            _count_pair(delta, *old, -1)
        if new is not None:
            _count_pair(delta, *new, 1)

        self._apply(delta)

    def _apply(self, delta: _Counts) -> None:
        plan = []
        for label, (dt, dh) in delta.items():
            if dt or dh:
                total, hits = self._counts.get(label, (0, 0))
                plan.append((label, total, hits, dt, dh))
        if not plan:
            return

        for label, total, hits, dt, dh in plan:
            _add_weight(self._pending, total, -hits)
            total += dt
            hits += dh
            self._correct += dh
            if total:
                self._counts[label] = (total, hits)
                _add_weight(self._pending, total, hits)
            else:
                del self._counts[label]
        self._cache = None

    def append(self, left: Hashable, right: Hashable) -> int:
        """Append one pair and return a fresh ID. Removed IDs stay retired."""
        row = (left, right)
        self._edit(None, row)
        row_id = self._next_id
        self._appended[row_id] = row
        self._next_id += 1
        return row_id

    def update(self, row_id: int, left: Hashable, right: Hashable) -> None:
        """Replace either or both values of an existing pair in one edit."""
        old = self._lookup(row_id)
        row = (left, right)
        self._edit(old, row)
        self._write(row_id, row)

    def batch_update(self, changes: Iterable[tuple[int, Hashable, Hashable]]) -> None:
        """Replace existing pairs atomically. The last edit for each ID wins.

        Stage all (row_id, left, right) triples before touching the table.
        Invalid IDs, invalid labels or an interrupted iterable leave it unchanged.
        """
        replacements: dict[int, _Row] = {}
        delta: _Counts = {}
        for row_id, left, right in changes:
            old = self._lookup(row_id)
            _validate(left)
            _validate(right)
            if row_id not in replacements:
                _count_pair(delta, *old, -1)
            replacements[row_id] = (left, right)
        for row in replacements.values():
            _count_pair(delta, *row, 1)
        self._apply(delta)
        for row_id, row in replacements.items():
            self._write(row_id, row)

    def remove(self, row_id: int) -> None:
        """Remove the pair with this ID, keeping all other IDs unchanged."""
        old = self._lookup(row_id)
        self._edit(old, None)
        if row_id < len(self._left):
            self._left[row_id] = self._right[row_id] = None
            self._removed.add(row_id)
        else:
            del self._appended[row_id]

    def scores(self) -> _Scores:
        """Return (micro accuracy, macro-F1) as exact fractions.

        Accuracy is the share of equal pairs. Macro-F1 averages over the
        union of classes present in either column. A class with h matching
        pairs and t total appearances contributes 2h/t. Both scores are zero
        for an empty table.
        """
        if self._cache is None:
            size = len(self)
            if size:
                if self._pending:
                    self._sum_f1 += _f1_change(self._pending)
                self._cache = (
                    Fraction(self._correct, size),
                    self._sum_f1 / len(self._counts),
                )
            else:
                self._sum_f1 = _ZERO
                self._cache = (_ZERO, _ZERO)
            self._pending.clear()
        return self._cache
