from bisect import bisect_right
from itertools import islice
from operator import itemgetter


TITLE = "Catalogue ranking with a strict cutoff bound"
IDEA = (
    "A minimum over the remaining title codes can certify that a small sorted "
    "block contains all contenders, including cutoff ties. Only tied titles need "
    "label normalization, though a low code later in the catalogue can force "
    "a full sort after the scan."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0:
        return ()
    n = len(rows)
    if n < 2:
        return tuple(rows)
    k = n if limit is None else min(n, limit)
    code = itemgetter(0)

    if 4 * k < n:
        rest = iter(rows)
        ordered = sorted(islice(rest, 2 * k), key=code)
        cutoff = ordered[k - 1][0]
        # Equality can admit another edition with an earlier label.
        if rows[-1][0] <= cutoff or min(rest, key=code)[0] <= cutoff:
            ordered = sorted(rows, key=code)
    else:
        ordered = sorted(rows, key=code)

    # Inspect one row beyond the requested positions to catch a split tie.
    size = len(ordered)
    stop = min(size, k + 1)
    i = 1
    while i < stop:
        left, right = ordered[i - 1], ordered[i]
        if left[0] != right[0]:
            i += 1
            continue
        end = i + 1
        if end == size or ordered[end][0] != left[0]:
            if left[1] != right[1] and secondary(right) < secondary(left):
                ordered[i - 1], ordered[i] = right, left
        else:
            end = bisect_right(ordered, left[0], end + 1, key=code)
            editions = ordered[i - 1:end]
            if i == k:
                ordered[i - 1] = min(editions, key=secondary)
            else:
                editions.sort(key=secondary)
                ordered[i - 1:end] = editions
        i = end + 1

    return tuple(ordered) if size == k else tuple(ordered[:k])
