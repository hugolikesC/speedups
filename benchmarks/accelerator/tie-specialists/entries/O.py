from collections import defaultdict
from heapq import nsmallest
from operator import itemgetter


TITLE = "Frame width buckets and stable slot sort"
IDEA = (
    "Group artworks by frame width in intake order, concatenate the groups "
    "from narrowest to widest and stably sort by slot alone. Short prefixes "
    "use a heap, while many distinct widths make grouping expensive."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if limit is not None and limit < len(rows).bit_length():
        return tuple(nsmallest(limit, rows, key=itemgetter(0, 1)))

    widths = defaultdict(list)
    for row in rows:
        widths[row[1]].append(row)

    ordered = []
    for width in sorted(widths):
        ordered.extend(widths[width])
    ordered.sort(key=itemgetter(0))
    if limit is not None and limit < len(ordered):
        del ordered[limit:]
    return tuple(ordered)
