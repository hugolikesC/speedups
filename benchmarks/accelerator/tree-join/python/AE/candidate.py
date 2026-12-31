"""Compute a count and product sum per root key without expanding the join."""

from collections import defaultdict
from operator import itemgetter


def _zero():
    return [0, 0]


def _intersect(left, right):
    """Multiply independent factors that depend on the same column."""
    if len(left) > len(right):
        left, right = right, left
    get = right.get
    return {k: (a * pair[0], b * pair[1])
            for k, (a, b) in left.items() if (pair := get(k)) is not None}


def _probe(rows, column, factor):
    """Use a compact offset array only for sufficiently many probes."""
    keys = map(itemgetter(column), rows)
    size = len(factor)
    if len(rows) >= 4 * size:
        low = min(factor)
        high = max(factor)
        width = high - low + 1
        if width <= 2 * size:
            cells = [None] * width
            for key, pair in factor.items():
                cells[key - low] = pair
            # Check both bounds before indexing, including for negative keys.
            return [cells[k - low] if low <= k <= high else None for k in keys]
    return map(factor.get, keys)


def _reduce(rows, label, branches):
    # Factors on the outgoing key are constant within a result group.
    fixed = branches.pop(label, None)
    streams = [_probe(rows, col, factor) for col, factor in branches.items()]
    result = defaultdict(_zero)
    if not streams:
        for row in rows:
            acc = result[row[label]]
            acc[0] += 1
            acc[1] += row[0]
    elif len(streams) == 1:
        for row, child in zip(rows, streams[0]):
            if child is not None:
                acc = result[row[label]]
                acc[0] += child[0]
                acc[1] += row[0] * child[1]
    else:
        # Only two columns can remain after removing the outgoing one.
        for row, a, b in zip(rows, *streams):
            if a is not None and b is not None:
                acc = result[row[label]]
                acc[0] += a[0] * b[0]
                acc[1] += row[0] * a[1] * b[1]
    return result if fixed is None else _intersect(result, fixed)


def solve(tables, edges, group):
    if not all(tables):
        return ()
    pending = [{} for _ in tables]
    for i in range(len(tables) - 1, -1, -1):
        label = edges[i - 1][2] if i else group
        factor = _reduce(tables[i], label, pending.pop())
        if not factor:
            return ()
        if i:
            parent, column, _ = edges[i - 1]
            branches = pending[parent]
            if column in branches:
                factor = _intersect(factor, branches[column])
                if not factor:
                    return ()
            branches[column] = factor
    return tuple((k, *factor[k]) for k in sorted(factor))
