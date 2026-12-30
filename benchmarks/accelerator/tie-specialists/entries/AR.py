from heapq import nsmallest
from operator import itemgetter


TITLE = "Verify time order and sort routes within tied minutes"
IDEA = (
    "Check minute order from the earlier endpoint and sort only equal-minute "
    "groups by route, restoring feed order on complete ties. A late inversion "
    "forces a restart from the original feed."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    n = len(rows)
    take = n if limit is None else min(limit, n)
    if take == 1:
        return (min(rows, key=itemgetter(0, 1)),)

    backwards = rows[0][0] > rows[-1][0]
    ordered = list(rows)
    if backwards:
        ordered.reverse()
    scan = iter(ordered)
    previous = next(scan)[0]
    covered = 0
    for i, row in enumerate(scan, 1):
        minute = row[0]
        if minute > previous:
            previous = minute
            continue
        if minute < previous:
            # The original sequence remains the authority for complete ties.
            both = itemgetter(0, 1)
            if 8 * take < n:
                return tuple(nsmallest(take, rows, key=both))
            ordered = sorted(rows, key=both)
            break
        if i < covered or i > take:
            continue

        start, end = i - 1, i + 1
        if end == n or ordered[end][0] != minute:
            left = ordered[start]
            if left[1] > row[1] or (backwards and left[1] == row[1]):
                ordered[start], ordered[i] = row, left
        else:
            while end < n and ordered[end][0] == minute:
                end += 1
            group = ordered[start:end]
            if backwards:
                group.reverse()
            group.sort(key=itemgetter(1))
            ordered[start:end] = group
            covered = end
            if end == n:
                break

    if take < n:
        return tuple(ordered[:take])
    return tuple(ordered)
