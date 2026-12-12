"""Partitioned numeric ranges with changing thresholds over Boolean fields."""
from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections import defaultdict
from collections.abc import Mapping
from operator import itemgetter

if __package__:
    from .cohorts import Report, Tally, _check, _ge, _integer, _key, _mask, _names, _planes, _posting, _sum_planes, positions
else:
    from cohorts import Report, Tally, _check, _ge, _integer, _key, _mask, _names, _planes, _posting, _sum_planes, positions

EMPTY = Report(Tally(0, 0, 0), Tally(0, 0, 0))


def _small(rows, start, stop, excluded, selected, k, limit):
    yes = no = unknown = y = z = u = 0
    for _, tag, truth, false, w in rows[start:stop]:
        if tag in excluded:
            continue
        if (truth & selected).bit_count() >= k:
            yes += 1
            y += w
        elif (false & selected).bit_count() >= limit:
            no += 1
            z += w
        else:
            unknown += 1
            u += w
    return Report(Tally(yes, no, unknown), Tally(y, z, u))


def _total(mask, chosen, opposite, weights):
    good = (mask & chosen).bit_count()
    bad = (mask & opposite).bit_count()
    counts = Tally(good, bad, mask.bit_count() - good - bad)
    if weights is None:
        return Report(counts, counts)
    y = z = total = 0
    for bit, plane in weights:
        part = mask & plane
        total += part.bit_count() << bit
        y += (part & chosen).bit_count() << bit
        z += (part & opposite).bit_count() << bit
    return Report(counts, Tally(y, z, total - y - z))


class _Partition:
    def __init__(self, rows, width, cutoff, weighted):
        rows.sort(key=itemgetter(0))
        self.rows = rows
        self.keys = [row[0] for row in rows]
        n = self.n = len(rows)
        if n <= cutoff:
            return
        # Store two independent rails in a single integer, one per outcome.
        # A full adder uses no shifts or integer addition, so carries cannot
        # jump between rows or between the yes and no halves.
        yes = _planes([row[2] for row in rows])
        no = _planes([row[3] for row in rows])
        self.rails = tuple((yes[k] if k < len(yes) else 0) |
                           ((no[k] if k < len(no) else 0) << n) for k in range(width))
        self.universe = (1 << (2 * n)) - 1
        self.weights = None
        if weighted:
            self.weights = tuple((bit, p) for bit, p in
                                 enumerate(_planes([row[4] for row in rows])) if p)
        ids = defaultdict(list)
        for i, row in enumerate(rows):
            ids[row[1]].append(i)
        self.exclusions = {tag: tuple(indices) if len(indices) * 256 < n else _mask(indices, n)
                           for tag, indices in ids.items()}

    def interval(self, lower, upper):
        lo = 0 if lower is None else bisect_left(self.keys, lower)
        hi = self.n if upper is None else bisect_right(self.keys, upper)
        return lo, hi

    def query(self, start, stop, excluded, selected, k, cutoff):
        if start >= stop:
            return EMPTY
        limit = selected.bit_count() - k + 1
        if stop - start <= cutoff:
            return _small(self.rows, start, stop, excluded, selected, k, limit)

        mask = (1 << stop) - (1 << start)
        for tag in excluded:
            mask &= ~_posting(self.exclusions.get(tag, 0), self.n)
        if not mask:
            return EMPTY
        if mask.bit_count() <= cutoff // 8:
            keep = [self.rows[i] for i in positions(mask)]
            return _small(keep, 0, len(keep), (), selected, k, limit)

        sums = _sum_planes(self.rails[j] for j in positions(selected))
        yes = _ge(sums, k, self.universe)
        both = yes if k == limit else _ge(sums, limit, self.universe)
        return _total(mask, yes, both >> self.n, self.weights)


class Windows:
    """A sorted index for numeric windows in one categorical partition.

    A query selects a single partition, an inclusive numeric interval,
    optional tag exclusions and a k-of-m Boolean test. Missing order keys
    never belong to a window. Field names are configured at construction.
    """
    def __init__(self, rows, *, order, metrics, partition=None, tag=None, weight=None,
                 cutoff=96):
        self.names = _names(metrics)
        if not self.names:
            raise ValueError("provide at least one Boolean column")
        self.bits = {name: 1 << j for j, name in enumerate(self.names)}
        self.width = len(self.names)
        _names([order])
        for name in (partition, tag, weight):
            if name is not None:
                _names([name])
        self.tagged = tag is not None
        self.partitioned = partition is not None
        self.cutoff = _integer(cutoff)
        if cutoff < 0:
            raise ValueError("cutoff must be nonnegative")
        groups = defaultdict(list)
        for row in rows:
            if not isinstance(row, Mapping):
                raise TypeError("each row must be a mapping")
            bucket = _key(row.get(partition) if self.partitioned else None)
            label = _key(row.get(tag) if self.tagged else None)
            mass = 1 if weight is None else _integer(row.get(weight))
            if mass < 0:
                raise ValueError("weight must be nonnegative")
            yes = no = 0
            for name, bit in self.bits.items():
                v = row.get(name)
                if v is True:
                    yes |= bit
                elif v is False:
                    no |= bit
                elif v is not None:
                    raise TypeError(f"{name} must be Boolean or null")
            value = row.get(order)
            if value is not None:
                groups[bucket].append((_integer(value), label, yes, no, mass))
        self.groups = {key: _Partition(data, self.width, cutoff, weight is not None)
                       for key, data in groups.items()}

    def columns(self, names=None):
        """Encode a subset of metric names as an integer, one bit per name."""
        if names is None:
            return (1 << self.width) - 1
        if type(names) is int:
            return _check(names, self.width)
        return sum(self.bits[name] for name in _names(names))

    def _arguments(self, partition, low, high, exclude):
        if low is not None:
            _integer(low)
        if high is not None:
            _integer(high)
        if partition is not None and not self.partitioned:
            raise ValueError("this index has no partitions")
        if isinstance(exclude, str):
            raise TypeError("supply a sequence of excluded tag values")
        denied = frozenset(map(_key, exclude))
        if denied and not self.tagged:
            raise ValueError("this index has no tags")
        return _key(partition), denied

    def query(self, k, columns=None, *, partition=None, low=None, high=None,
              exclude=()) -> Report:
        """Return counts and weight sums. See columns() for metric ordering."""
        selected = self.columns(columns)
        _integer(k)
        key, denied = self._arguments(partition, low, high, exclude)
        group = self.groups.get(key)
        if group is None:
            return EMPTY
        a, b = group.interval(low, high)
        return group.query(a, b, denied, selected, k, self.cutoff)

    def freeze(self, k, columns=None) -> Frozen:
        """Pay one linear pass for a repeated fixed rule."""
        return Frozen(self, _integer(k), self.columns(columns))


def _add(prefix, tag, value):
    previous = list(prefix[-1])
    previous[tag] += 1
    previous[3 + tag] += value
    prefix.append(tuple(previous))


class Frozen:
    """Sorted prefix totals for a fixed vote, also indexed by excluded tag."""
    def __init__(self, index, k, selected):
        self.index = index
        self.data = {}
        limit = selected.bit_count() - k + 1
        for key, group in index.groups.items():
            prefix, tags = [(0,) * 6], {}
            for i, (_, tag, yes, no, mass) in enumerate(group.rows):
                t = (0 if (yes & selected).bit_count() >= k else
                     1 if (no & selected).bit_count() >= limit else 2)
                _add(prefix, t, mass)
                if index.tagged:
                    if tag not in tags:
                        tags[tag] = [], [(0,) * 6]
                    positions_, partial = tags[tag]
                    positions_.append(i)
                    _add(partial, t, mass)
            self.data[key] = prefix, tags

    def query(self, *, partition=None, low=None, high=None, exclude=()) -> Report:
        key, denied = self.index._arguments(partition, low, high, exclude)
        group = self.index.groups.get(key)
        if group is None:
            return EMPTY
        a, b = group.interval(low, high)
        if a >= b:
            return EMPTY
        prefix, tags = self.data[key]
        total = [right - left for left, right in zip(prefix[a], prefix[b])]
        for tag in denied:
            if tag in tags:
                ids, partial = tags[tag]
                lo, hi = partial[bisect_left(ids, a)], partial[bisect_left(ids, b)]
                for i in range(6):
                    total[i] -= hi[i] - lo[i]
        return Report(Tally(*total[:3]), Tally(*total[3:]))
