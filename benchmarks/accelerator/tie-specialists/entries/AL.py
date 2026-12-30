from bisect import bisect_right
from operator import itemgetter


TITLE = "Chapter sorting with page range checks only on ties"
IDEA = (
    "Sort by chapter code and resolve only ties that reach the requested prefix. "
    "Two ranges starting on the same page need only their end pages compared, "
    "but large groups with different ranges can still require a full second sort."
)


def _longer(left, right):
    if left == right:
        return False
    a, b = left.split("-")
    c, d = right.split("-")
    if a == c:
        return int(b) > int(d)
    return int(b) - int(a) > int(d) - int(c)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    code_of = itemgetter(0)
    ordered = sorted(rows, key=code_of)
    n = len(ordered)
    keep = n if limit is None else min(n, limit)
    previous = ordered[0][0]
    handled = 0

    # Inspect one row beyond the cutoff to detect a tie across it.
    for i in range(1, min(n, keep + 1)):
        code = ordered[i][0]
        if code != previous:
            previous = code
            continue
        if i < handled:
            continue

        left, right = ordered[i - 1], ordered[i]
        if i + 1 == n or ordered[i + 1][0] != code:
            if _longer(left[2], right[2]):
                ordered[i - 1], ordered[i] = right, left
            continue

        handled = bisect_right(ordered, code, i + 2, key=code_of)
        group = ordered[i - 1:handled]
        if left[2] == right[2] and all(row[2] == left[2] for row in group):
            continue
        if i == keep:
            ordered[i - 1] = min(group, key=secondary)
            break
        group.sort(key=secondary)
        ordered[i - 1:handled] = group

    return tuple(ordered) if keep == n else tuple(ordered[:keep])
