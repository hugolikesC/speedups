from bisect import insort_right
from itertools import islice
from operator import itemgetter

TITLE = "Stable accession shortlist with a replacement budget"
IDEA = (
    "A sorted shortlist rejects higher accession codes before reading the shelf number. "
    "Frequent replacements can shift many entries, so a budget limits insertions "
    "before a stable sort of the surviving rows and unread tail."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    n = len(rows)
    if limit is None or limit >= n:
        return tuple(sorted(rows, key=itemgetter(0, 1)))
    if 4 * limit >= n:
        return tuple(sorted(rows, key=itemgetter(0, 1))[:limit])

    stream = iter(rows)
    # Unique admission numbers preserve ties and keep payloads out of comparisons.
    best = [(r[0], r[1], i, r) for i, r in enumerate(islice(stream, limit))]
    best.sort()
    ceiling = best[-1][0]
    serial = limit
    # Each insertion moves at most limit references in the sorted list.
    stop_at = limit + 16 * n // limit
    for row in stream:
        if row[0] > ceiling:
            continue
        if row[0] == ceiling and row[1] >= best[-1][1]:
            continue
        best.pop()
        insort_right(best, (row[0], row[1], serial, row))
        serial += 1
        ceiling = best[-1][0]
        if serial == stop_at:
            # Discarded rows already have at least limit predecessors.
            survivors = list(map(itemgetter(3), best))
            survivors.extend(stream)
            survivors.sort(key=itemgetter(0, 1))
            return tuple(survivors[:limit])
    return tuple(map(itemgetter(3), best))
