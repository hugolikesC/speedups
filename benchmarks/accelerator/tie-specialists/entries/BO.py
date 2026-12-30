from collections import defaultdict
from itertools import chain, islice
from operator import itemgetter


TITLE = "Stable weekly view buckets for help articles"
IDEA = (
    "For a large single section, group articles by their seven-day view totals "
    "and sort only the distinct totals, keeping each list in export order. "
    "When nearly every total differs, building the lists adds overhead."
)


def _views(row):
    return sum(row[2])


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    n = len(rows)
    if n == 1:
        return (rows[0],)
    if limit == 1:
        return (min(rows, key=lambda row: (row[0], -sum(row[2]))),)

    if n < 128:
        ordered = sorted(rows, key=_views, reverse=True)
        ordered.sort(key=itemgetter(0))
    else:
        first = rows[0][0]
        single = True
        buckets = defaultdict(list)
        for row in rows:
            if row[0] != first:
                single = False
            buckets[sum(row[2])].append(row)

        totals = sorted(buckets, reverse=True)
        ordered = chain.from_iterable(map(buckets.__getitem__, totals))
        if not single:
            # A stable pass preserves descending readership inside each section.
            ordered = sorted(ordered, key=itemgetter(0))

    if limit is not None and limit < n:
        ordered = islice(ordered, limit)
    return tuple(ordered)
