"""Exact counts and weight totals for a tree of equality joins."""

from itertools import groupby
from operator import itemgetter


def _intersect(left, right):
    """Combine independent branches constrained by the same parent column."""
    if len(left) > len(right):
        left, right = right, left
    find = right.get
    result = {}
    for key, (count, total) in left.items():
        pair = find(key)
        if pair is not None:
            result[key] = count * pair[0], total * pair[1]
    return result


def _clustered(rows, project):
    # This sample only selects a path. Neither path assumes global order.
    changes = 0
    for start in (0, (len(rows) - 9) // 2, len(rows) - 9):
        last = project(rows[start])
        for i in range(start + 1, start + 9):
            current = project(rows[i])
            if current != last:
                changes += 1
                if changes > 3:
                    return False
                last = current
    return True


def _runs(rows, axis, factors, project):
    """Resolve branch lookups once per equal run of all relevant columns."""
    result = {}
    weight = itemgetter(0)
    for _, run in groupby(rows, project):
        first = next(run)
        ways = scale = 1
        for column, table in factors:
            pair = table.get(first[column])
            if pair is None:
                break
            ways *= pair[0]
            scale *= pair[1]
        else:
            # Unused columns can differ. The run has one output label.
            weights = list(map(weight, run))
            key = first[axis]
            count, total = result.get(key, (0, 0))
            result[key] = (
                count + (1 + len(weights)) * ways,
                total + (first[0] + sum(weights)) * scale,
            )
    return result


def _reduce(rows, axis, branches):
    # The output column's own branch is applied after the sum. At most
    # two other columns remain. Probe the smaller key set first.
    factors = sorted(branches.items(), key=lambda link: len(link[1]))
    if len(rows) >= 64:
        project = itemgetter(axis, *branches)
        if _clustered(rows, project):
            return _runs(rows, axis, factors, project)

    result = {}
    prior = result.get
    if not factors:
        for row in rows:
            key = row[axis]
            count, total = prior(key, (0, 0))
            result[key] = count + 1, total + row[0]
        return result

    a, first = factors[0]
    find = first.get
    other = None
    if len(factors) == 2:
        b, second = factors[1]
        other = second.get

    # With rows ordered by output alone, the child keys can vary on every
    # row. Accumulate that output run locally and reopen it if it recurs.
    current = None
    count = total = 0
    for row in rows:
        pair = find(row[a])
        if pair is None:
            continue
        ways, scale = pair
        if other is not None:
            pair = other(row[b])
            if pair is None:
                continue
            ways *= pair[0]
            scale *= pair[1]
        if row[axis] != current:
            if count:
                result[current] = count, total
            current = row[axis]
            count, total = prior(current, (0, 0))
        count += ways
        total += row[0] * scale
    if count:
        result[current] = count, total
    return result


def solve(tables, edges, group):
    """Return (label, count, weighted total) triples in ascending label order."""
    if not all(tables):
        return ()
    pending = [{} for _ in tables]
    for i in range(len(tables) - 1, -1, -1):
        branches = pending.pop()
        if i:
            parent, column, axis = edges[i - 1]
        else:
            axis = group

        aligned = branches.pop(axis, None)
        summary = _reduce(tables[i], axis, branches)
        if aligned is not None:
            summary = _intersect(summary, aligned)
        if not summary:
            return ()
        if i:
            target = pending[parent]
            if column in target:
                summary = _intersect(summary, target[column])
                if not summary:
                    return ()
            target[column] = summary

    return tuple((key, n, value) for key, (n, value) in sorted(summary.items()))
