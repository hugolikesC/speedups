"""Exact common-prefix ordering for sequences of hashable values.

The order maximizes the sum of longest common prefixes of adjacent rows.
For each nonempty prefix shared by k rows, at most k-1 adjacent pairs can
share that prefix. A depth-first traversal puts those k rows together at
every depth, attaining all the upper bounds simultaneously. Each adjacent
pair contributes once per shared prefix, so this proves optimality.

Branches appear in the order their first members entered the input. An
ending row precedes its strict extensions. Duplicates retain input order.
Only hashing and equality are required of individual items. Identity counts
as equality, as in Python containers. No ordering comparison of items is
used, and a hash collision never serves as evidence of an equal prefix.

The radix traversal uses an explicit stack and O(n) working indices for n
rows. It discards a bucket as soon as it becomes a singleton. In auto mode
bounded slice comparisons skip shared spans on built-in sequences. Choose
method='radix' for the plain one-item-at-a-time implementation. Inputs must
remain unchanged during a call.
"""
from __future__ import annotations

from collections.abc import Hashable, Iterable, Sequence
from operator import index

Row = Sequence[Hashable]
Rows = Sequence[Row]

_NATIVE = (bytes, str, tuple, list)
_STABLE_ITEMS = _NATIVE + (bytearray, range)
_SLICE_LIMIT = 16384


def _match_end(a: Row, b: Row, start: int, end: int) -> int:
    """First mismatch in [start, end), or end. Both rows reach end."""
    # Identical generic rows can produce distinct unequal tokens on each
    # read, for example a floating-point array containing a NaN.
    if start >= end or (a is b and type(a) in _STABLE_ITEMS):
        return end
    if end - start > 8 and type(a) is type(b) and type(a) in _NATIVE:
        x, y = a[start], b[start]
        if x is not y and not (x == y):
            return start
        width = 32
        while end - start > 8:
            stop = min(start + width, end)
            if a[start:stop] == b[start:stop]:
                start = stop
                width = min(width * 4, _SLICE_LIMIT)
                continue
            # A mismatch lies in this block. Discard a matching left half
            # before comparing the right half to avoid rescanning a long stem.
            end = stop
            while end - start > 8:
                mid = (start + end) // 2
                if a[start:mid] == b[start:mid]:
                    start = mid
                else:
                    end = mid
            break
    while start < end:
        x, y = a[start], b[start]
        if x is not y and not (x == y):
            break
        start += 1
    return start


def ordered_lcp(sequences: Rows, order: Iterable[int]) -> list[int]:
    """Return one prefix length per supplied index, starting with zero.

    An empty order gives an empty list. Subsets and repeated indices are
    supported. The first supplied index also goes through normal indexing.
    """
    it = iter(order)
    try:
        first = next(it)
    except StopIteration:
        return []
    prev = sequences[first]
    out = [0]
    for i in it:
        row = sequences[i]
        out.append(_match_end(prev, row, 0, min(len(prev), len(row))))
        prev = row
    return out


def _shared_end(rows: Rows, ids: list[int], depth: int, cap: int | None = None) -> int:
    """Advance past a span shared by the whole bucket, bounded per probe."""
    first = rows[ids[0]]
    kind = type(first)
    finish = len(first)
    if cap is not None and cap < finish:
        finish = cap
    if kind not in _NATIVE or depth == finish:
        return depth
    last = rows[ids[-1]]
    if len(last) == depth:
        return depth
    x, y = first[depth], last[depth]
    if x is not y and not (x == y):
        return depth
    native_stem = kind is bytes or kind is str
    width = _SLICE_LIMIT if native_stem else 8
    while depth < finish:
        limit = min(depth + width, finish)
        end = limit
        key = first[depth:end]
        for pos in range(len(ids)-1, 0, -1):
            other = rows[ids[pos]]
            if other is first:
                continue
            if type(other) is kind:
                if native_stem:
                    if other.startswith(key, depth):
                        continue
                elif other[depth:end] == key:
                    continue
            end = _match_end(first, other, depth, min(end, len(other)))
            if end == depth:
                return depth
            key = first[depth:end]
        if end < limit:
            return end
        depth = end
        width = min(width * 4, _SLICE_LIMIT)
    return depth


def _split(rows: Rows, ids: list[int], depth: int):
    """Partition by the next item, keeping ended rows out of the key space."""
    ends: list[int] = []
    branches: dict[Hashable, int | list[int]] = {}
    for i in ids:
        row = rows[i]
        if len(row) == depth:
            ends.append(i)
            continue
        token = row[depth]
        bucket = branches.get(token)
        if bucket is None:
            branches[token] = i
        elif type(bucket) is int:
            branches[token] = [bucket, i]
        else:
            bucket.append(i)

    return ends, branches


def _traverse(rows: Rows, method: str, with_lcp: bool) -> tuple[list[int], list[int]]:
    if method not in ('auto', 'radix'):
        raise ValueError("method must be 'auto' or 'radix'")
    n = len(rows)
    if n < 2:
        return list(range(n)), [0]*n if with_lcp else []
    out: list[int] = []
    lcp: list[int] = []
    # Every pending bucket carries its known prefix depth and the exact
    # boundary length to emit for its first member. Singletons stay as ints.
    stack: list[tuple[list[int] | int, int, int]] = [(list(range(n)), 0, 0)]
    while stack:
        ids, depth, before = stack.pop()
        if type(ids) is int:
            out.append(ids)
            if with_lcp:
                lcp.append(before)
            continue
        if len(ids) == 2:
            i, j = ids
            a, b = rows[i], rows[j]
            # The only reason to reverse two first-seen rows is that the
            # second ends at a strict prefix of the first.
            if with_lcp or len(b) < len(a):
                shared = _match_end(a, b, depth, min(len(a), len(b)))
                if shared == len(b) < len(a):
                    i, j = j, i
                if with_lcp:
                    lcp.extend((before, shared))
            out.extend((i, j))
            continue

        if method == 'auto':
            depth = _shared_end(rows, ids, depth)
        ends, branches = _split(rows, ids, depth)
        if ends:
            out.extend(ends)
            if with_lcp:
                lcp.append(before)
                lcp.extend([depth]*(len(ends)-1))
            before = depth
        if not branches:
            continue
        if len(branches) + len(ends) == len(ids):
            # Every branch has only one member. The dict already preserves
            # sibling order, so no stack entries or tail scans are needed.
            out.extend(branches.values())
            if with_lcp:
                lcp.append(before)
                lcp.extend([depth]*(len(branches)-1))
            continue
        # Push siblings in reverse insertion order. Only the first one
        # inherits the boundary from the parent.
        for child in reversed(branches.values()):
            stack.append((child, depth+1, depth))
        if before != depth:
            stack[-1] = (child, depth+1, before)
    return out, lcp


def prefix_order(sequences: Rows, *, method: str = 'auto') -> list[int]:
    """Return an optimal, stable permutation of the input indices."""
    return _traverse(sequences, method, False)[0]


def prefix_plan(sequences: Rows, *, method: str = 'auto') -> tuple[list[int], list[int]]:
    """Return the order and its adjacent prefix lengths in one traversal."""
    return _traverse(sequences, method, True)


def _deep_groups(rows: Rows, depth: int) -> list[list[int]]:
    """Keep only indices for long keys, dropping unique tails as we split."""
    n = len(rows)
    result: list[list[int] | None] = [None]*n
    stack = [(list(range(n)), 0)]
    while stack:
        ids, start = stack.pop()
        end = _shared_end(rows, ids, start, depth)
        if end == depth:
            result[ids[0]] = ids
            continue
        ends, branches = _split(rows, ids, end)
        if ends:
            result[ends[0]] = ends
        for child in branches.values():
            if type(child) is int:
                result[child] = [child]
            elif end+1 == depth:
                result[child[0]] = child
            else:
                stack.append((child, end+1))
    return [group for group in result if group is not None]


def prefix_groups(sequences: Rows, depth: int) -> list[list[int]]:
    """Group equal prefixes of at most depth items in first-occurrence order.

    Rows shorter than depth group only with identical short rows. Members of
    each group retain input order. The result includes singleton groups.
    Short native keys use a direct dictionary. For long keys and mixed
    sequence types, a sparse traversal compares only to the requested depth.
    """
    depth = index(depth)
    if depth < 0:
        raise ValueError('depth must be nonnegative')
    n = len(sequences)
    if not n:
        return []
    if not depth or n == 1:
        return [list(range(n))]
    kind = type(sequences[0])
    groups = {}
    if (kind in (str, bytes, tuple) and
            (depth <= 64 or all(len(row) <= 64 for row in sequences)) and
            all(type(row) is kind for row in sequences)):
        for i, row in enumerate(sequences):
            groups.setdefault(row[:depth], []).append(i)
        return list(groups.values())
    return _deep_groups(sequences, depth)
