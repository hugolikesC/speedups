"""Exact ordered reduction of a fixed sequence under batches of point replacements."""
from __future__ import annotations

from itertools import chain
from operator import index
from typing import NamedTuple


class UpdateStats(NamedTuple):
    strategy: str
    distinct_positions: int
    merges: int


def normalize(updates, size):
    """Validate positions first. Repeated writes retain only the final record."""
    patch = {}
    for position, record in updates:
        i = index(position)
        if i < 0 or i >= size:
            raise IndexError("position outside the fixed sequence")
        patch[i] = record
    return patch


def _pairs(row, combine):
    # Use the same iterator twice to obtain adjacent pairs in source order.
    cursor = iter(row)
    above = list(map(combine, cursor, cursor))
    if len(above) != len(row) // 2:
        raise RuntimeError("combine raised StopIteration")
    if len(row) & 1:
        above.append(row[-1])
    return above


def _layers(row, combine):
    levels = [row]
    while len(row) > 1:
        row = _pairs(row, combine)
        levels.append(row)
    return levels


class Aggregate:
    """Maintain an ordered associative aggregate with optional record projection.

    combine must be pure and associative. Aggregates must stay immutable.
    If prune=True, equal aggregate values must be interchangeable at every
    level. Use prune=False when equality does not establish that property.

    The sequence length is fixed. A successful apply returns the current
    aggregate. No changes are visible between assignments within a batch.
    Call from one thread, without reentering from an iterator or callback.
    """

    def __init__(self, records, combine, identity, *, project=None, prune=True,
                 adaptive=True):
        self._combine, self._identity = combine, identity
        self._project, self._prune = project, prune
        self._adaptive = adaptive
        try:
            leaves = list(records) if project is None else [project(x) for x in records]
            self._levels = _layers(leaves, combine)
        except StopIteration as exc:
            raise RuntimeError("aggregate callback raised StopIteration") from exc
        self.last = UpdateStats("build", len(leaves), max(0, len(leaves) - 1))

    def __len__(self):
        return len(self._levels[0])

    @property
    def value(self):
        root = self._levels[-1]
        return root[0] if root else self._identity

    def apply(self, updates):
        """Apply (position, record) pairs as one batch and return the new value."""
        try:
            patch = normalize(updates, len(self))
        except StopIteration as exc:
            raise RuntimeError("position callback raised StopIteration") from exc
        return self._patch(patch)

    def _patch(self, patch):
        levels = self._levels
        leaves = levels[0]
        n = len(leaves)
        k = len(patch)
        if not k:
            self.last = UpdateStats("empty", 0, 0)
            return self.value
        project, prune = self._project, self._prune
        journal = []
        try:
            if self._adaptive and k >= 8 and 2*k >= n:
                # Dense work is cheaper to stage in a new list. All levels
                # are current on return, even if the next update is sparse.
                fresh = leaves.copy()
                if project is None:
                    for i, x in patch.items():
                        fresh[i] = x
                else:
                    for i, x in patch.items():
                        fresh[i] = project(x)
                if prune and fresh == leaves:
                    mode, merges = "unchanged", 0
                else:
                    levels = _layers(fresh, self._combine)
                    mode, merges = "dense", n-1
            else:
                dirty = []
                for i, x in patch.items():
                    v = x if project is None else project(x)
                    old = leaves[i]
                    if prune and (v is old or v == old):
                        continue
                    journal.append((leaves, i, old))
                    leaves[i] = v
                    dirty.append(i)
                levels, mode, merges = self._repair(dirty, journal)
        except BaseException as exc:
            for row, where, old in reversed(journal):
                row[where] = old
            if isinstance(exc, StopIteration):
                raise RuntimeError("aggregate callback raised StopIteration") from exc
            raise
        self._levels = levels
        self.last = UpdateStats(mode, k, merges)
        return levels[-1][0]

    def _repair(self, dirty, journal):
        levels = self._levels
        combine, prune, adaptive = self._combine, self._prune, self._adaptive
        if not dirty:
            return levels, "unchanged", 0
        dirty.sort()
        mode, merges = "sparse", 0
        for level in range(len(levels) - 1):
            below, above = levels[level], levels[level+1]
            size, count = len(below), len(dirty)
            if not count:
                break
            if count == 1:
                # A single remaining path needs no sets or parent lists.
                i = dirty[0]
                for h in range(level, len(levels) - 1):
                    below, above = levels[h], levels[h+1]
                    left = i & ~1
                    i >>= 1
                    v = below[left]
                    if left+1 < len(below):
                        v = combine(v, below[left+1])
                        merges += 1
                    old = above[i]
                    if prune and (v is old or v == old):
                        break
                    journal.append((above, i, old))
                    above[i] = v
                break

            if adaptive and count >= 8:
                start, stop = dirty[0], dirty[-1]+1
                if stop-start <= 2*count and 2*(stop-start) <= size:
                    # A tight cluster warrants one aligned slice, including
                    # any short holes and the sibling at each exposed edge.
                    a, b = start // 2, (stop + 1) // 2
                    window = below[2*a:2*b]
                    fresh = _pairs(window, combine)
                    merges += len(window) // 2
                    old = above[a:b]
                    mode = "span"
                    if prune and fresh == old:
                        break
                    journal.append((above, slice(a, b), old))
                    above[a:b] = fresh
                    dirty = range(a, b)
                    continue
                if 4*count >= size:
                    # Rebuild the remaining suffix of the hierarchy.
                    new = levels[:level] + _layers(below, combine)
                    return new, "bulk", merges + size - 1

            # Sorted positions let us visit each affected parent only once.
            parents = []
            previous = -1
            for i in dirty:
                p = i >> 1
                if p == previous:
                    continue
                previous = p
                left = p << 1
                v = below[left]
                if left + 1 < size:
                    v = combine(v, below[left+1])
                    merges += 1
                old = above[p]
                if prune and (v is old or v == old):
                    continue
                journal.append((above, p, old))
                above[p] = v
                parents.append(p)
            dirty = parents
        return levels, mode, merges


class BlockStats(NamedTuple):
    strategy: str
    blocks_scanned: int
    records_scanned: int
    merges: int


class BlockAggregate:
    """Use an exact ordered block reduction as a faster bottom layer.

    summarize(block) must return exactly the same aggregate as folding that
    block from left to right. It may fuse projection and reduction. It must
    not retain or mutate its argument. Blocks are never empty.
    """

    def __init__(self, records, combine, identity, summarize, *, width=32, prune=True):
        width = index(width)
        if width <= 0:
            raise ValueError("width must be positive")
        seq = records if type(records) is list else list(records)
        n = len(seq)
        self._n, self._width = n, width
        self._summarize = summarize
        self._blocks = blocks = [seq[i:i+width] for i in range(0, n, width)]
        try:
            values = [summarize(b) for b in blocks]
        except StopIteration as exc:
            raise RuntimeError("block callback raised StopIteration") from exc
        self._upper = Aggregate(values, combine, identity, prune=prune)
        self._pending = [None] * len(blocks)
        self.last = BlockStats("build", len(values), n, self._upper.last.merges)

    def __len__(self):
        return self._n

    @property
    def value(self):
        return self._upper.value

    def apply(self, updates):
        blocks, pending, width = self._blocks, self._pending, self._width
        n, summarize = self._n, self._summarize
        # Coalesce directly into temporary block copies, avoiding a second
        # dictionary of per-position replacements. Keep the originals intact.
        touched = []
        start = stop = 0
        try:
            if (type(updates) in (list, tuple) and n >= max(64, 8*width)
                    and 2*len(updates) >= n):
                # A large materialized patch can avoid random block lookups.
                # Repeated writes count toward the threshold too.
                flat = list(chain.from_iterable(blocks))
                for pos, x in updates:
                    i = index(pos)
                    if i < 0 or i >= n:
                        raise IndexError("position outside the fixed sequence")
                    flat[i] = x
                fresh = [flat[i:i+width] for i in range(0, n, width)]
                values = {j: summarize(b) for j, b in enumerate(fresh)}
                result = self._upper._patch(values)
                self._blocks = fresh
                self.last = BlockStats("refresh", len(fresh), n, self._upper.last.merges)
                return result

            for pos, x in updates:
                i = index(pos)
                # Keep the most recent block hot for clustered writes.
                if start <= i < stop:
                    b[i-start] = x
                    continue
                if i < 0 or i >= n:
                    raise IndexError("position outside the fixed sequence")
                j = i // width
                b = pending[j]
                if b is None:
                    touched.append(j)
                    pending[j] = b = blocks[j].copy()
                start = j*width
                stop = start + len(b)
                b[i-start] = x
            if not touched:
                self.last = BlockStats("empty", 0, 0, 0)
                return self.value
            values = {j: summarize(pending[j]) for j in touched}
            result = self._upper._patch(values)
        except BaseException as exc:
            for j in touched:
                pending[j] = None
            if isinstance(exc, StopIteration):
                raise RuntimeError("block callback raised StopIteration") from exc
            raise
        scanned = len(touched) * width
        if pending[-1] is not None:
            scanned -= width - len(blocks[-1])
        for j in touched:
            blocks[j], pending[j] = pending[j], None
        state = self._upper.last
        self.last = BlockStats(state.strategy, len(touched), scanned, state.merges)
        return result
