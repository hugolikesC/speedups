"""Exact counts and product sums on a tree of tables."""

from collections import Counter
from itertools import repeat
from operator import itemgetter


def _intersect(left, right):
    """Multiply independent factors indexed by the same column."""
    if len(left) > len(right):
        left, right = right, left
    find = right.get
    return {
        key: (n * other[0], total * other[1])
        for key, (n, total) in left.items()
        if (other := find(key)) is not None
    }


def _frequencies(rows):
    for row, n in Counter(rows).items():
        yield row, n, n * row[0]


def _by_keys(rows, project):
    # Weights can all differ even when the joins and output key coincide.
    sums = {}
    find = sums.get
    for row in rows:
        key = project(row)
        acc = find(key)
        if acc is None:
            sums[key] = [1, row[0]]
        else:
            acc[0] += 1
            acc[1] += row[0]
    for key, (count, total) in sums.items():
        yield key, count, total


def _bag(rows, columns):
    """Return (record, count, weight sum) entries and their key positions."""
    if len(rows) >= 256:
        # Sample both adjacent and distant rows. This only chooses a layout.
        step = (len(rows) - 64) // 64
        probe = rows[:64] + rows[64::step][:64]
        if len(set(probe)) <= 120:
            return _frequencies(rows), columns
        if len(columns) < 3:
            # Unused keys may conceal repeats. Keep the weight at position 0.
            project = itemgetter(0, *columns)
            if len(set(map(project, probe))) <= 120:
                return _frequencies(map(project, rows)), range(1, len(columns) + 1)
        if len(columns) > 1:
            keys = itemgetter(*columns)
            if len(set(map(keys, probe))) <= 48:
                return _by_keys(rows, keys), range(len(columns))
    return zip(rows, repeat(1), map(itemgetter(0), rows)), columns


def _message(rows, output, by_column):
    # A factor on the output key is constant over its entire group.
    shared = by_column[output]
    others = [c for c in (1, 2, 3) if c != output and by_column[c] is not None]
    others.sort(key=lambda c: len(by_column[c]))
    first = by_column[others[0]].get if others else None
    second = by_column[others[1]].get if len(others) == 2 else None

    entries, positions = _bag(rows, (output, *others))
    dest = positions[0]
    a = positions[1] if first else None
    b = positions[2] if second else None
    sums = {}
    find = sums.get
    for row, count, total in entries:
        if first is not None:
            pair = first(row[a])
            if pair is None:
                continue
            if second is not None:
                extra = second(row[b])
                if extra is None:
                    continue
                count *= extra[0]
                total *= extra[1]
            count *= pair[0]
            total *= pair[1]
        key = row[dest]
        acc = find(key)
        if acc is None:
            sums[key] = [count, total]
        else:
            acc[0] += count
            acc[1] += total
    return sums if shared is None else _intersect(sums, shared)


def solve(tables, edges, group):
    if not all(tables):
        return ()
    # Transpose child messages into one dictionary per active parent column.
    pending = [[None] * 4 for _ in tables]
    for i in reversed(range(1, len(tables))):
        parent, a, b = edges[i - 1]
        message = _message(tables[i], b, pending.pop())
        columns = pending[parent]
        if columns[a] is not None:
            message = _intersect(columns[a], message)
        if not message:
            return ()
        columns[a] = message

    root = _message(tables[0], group, pending[0])
    return tuple((label, *root[label]) for label in sorted(root))
