"""Stable selection from a single award tier."""

from itertools import chain, islice
from operator import itemgetter


TITLE = "Round-one cutoff and stable award buckets"
IDEA = ("With every award in the same tier, enough round-one awards settle a short "
        "prefix immediately. If those awards are scarce, the initial scan can add "
        "a pass before grouping the rows into twelve buckets in arrival order.")


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    n = len(rows)
    if n <= 12:
        return tuple(sorted(rows, key=itemgetter(1))[:limit])

    if limit is not None and limit <= n // 12:
        first = tuple(islice((row for row in rows if row[1] == 1), limit))
        if len(first) == limit:
            return first

    # Index directly by round, leaving position zero empty.
    buckets = ((), [], [], [], [], [], [], [], [], [], [], [], [])
    for row in rows:
        buckets[row[1]].append(row)
    ordered = chain.from_iterable(buckets)
    if limit is None or limit >= n:
        return tuple(ordered)
    return tuple(islice(ordered, limit))
