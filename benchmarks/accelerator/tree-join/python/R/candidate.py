"""Exact grouped counts and signed product sums for an equality-join tree."""

from collections import Counter, defaultdict
from operator import countOf, itemgetter


def _zero_pair():
    return [0, 0]


def _compress(rows, columns, uniform, counts_only):
    project = itemgetter(*columns)
    if counts_only or uniform:
        counts = Counter(map(project, rows))
        if counts_only:
            return counts
        # The common weight of this table is already in the final multiplier.
        return {key: (n, n) for key, n in counts.items()}

    groups = defaultdict(_zero_pair)
    if len(rows) >= 128:
        signature = itemgetter(*columns, 0)
        # A sample selects a counting method only. Both read all the rows.
        if len(set(map(signature, rows[:64]))) <= 32:
            single = len(columns) == 1
            for entry, n in Counter(map(signature, rows)).items():
                key = entry[0] if single else entry[:-1]
                pair = groups[key]
                pair[0] += n
                pair[1] += n * entry[-1]
            return groups

    if len(columns) == 1:
        column = columns[0]
        for row in rows:
            pair = groups[row[column]]
            pair[0] += 1
            pair[1] += row[0]
    else:
        for row in rows:
            pair = groups[project(row)]
            pair[0] += 1
            pair[1] += row[0]
    return groups


def _intersect(left, right, counts_only):
    """Multiply independent branches that require the same column value."""
    if len(left) > len(right):
        left, right = right, left
    lookup = right.get
    if counts_only:
        return {k: n * m for k, n in left.items() if (m := lookup(k)) is not None}
    return {k: (n * p[0], w * p[1]) for k, (n, w) in left.items()
            if (p := lookup(k)) is not None}


def _fold(groups, children, counts_only):
    if not children:
        return groups
    # The outgoing key uses one of three columns, leaving at most two others.
    tables = iter(children.values())
    first = next(tables).get
    second = next(tables, None)
    result = defaultdict(int if counts_only else _zero_pair)
    for key, local in groups.items():
        a = first(key[1])
        if a is None:
            continue
        if second is not None:
            b = second.get(key[2])
            if b is None:
                continue
            a = a * b if counts_only else (a[0] * b[0], a[1] * b[1])
        if counts_only:
            result[key[0]] += local * a
        else:
            pair = result[key[0]]
            pair[0] += local[0] * a[0]
            pair[1] += local[1] * a[1]
    return result


def solve(tables, edges, group):
    if any(not rows for rows in tables):
        return ()

    weight = itemgetter(0)
    scale = 1
    uniform = [False] * len(tables)
    for i, rows in enumerate(tables):
        w = rows[0][0]
        if (rows[-1][0] == w == rows[len(rows) // 2][0]
                and countOf(map(weight, rows), w) == len(rows)):
            uniform[i] = True
            scale *= w
            if not scale:
                break
    counts_only = scale == 0 or all(uniform)

    pending = [{} for _ in tables]
    for i in range(len(tables) - 1, -1, -1):
        if i:
            parent, slot, outgoing = edges[i - 1]
        else:
            outgoing = group
        children = pending.pop()
        # A constraint on the outgoing column factors out of the local sum.
        gate = children.pop(outgoing, None)
        columns = (outgoing, *children)
        groups = _compress(tables[i], columns, uniform[i], counts_only)
        summary = _fold(groups, children, counts_only)
        del groups
        if gate is not None:
            summary = _intersect(summary, gate, counts_only)
        if i:
            siblings = pending[parent]
            if slot in siblings:
                summary = _intersect(siblings[slot], summary, counts_only)
            siblings[slot] = summary
        if not summary:
            return ()

    if counts_only:
        return tuple((k, n, n * scale) for k, n in sorted(summary.items()))
    return tuple((k, n, w * scale) for k, (n, w) in sorted(summary.items()))
