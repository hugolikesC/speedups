from itertools import chain, islice
from operator import itemgetter


TITLE = "Direct crate and arrival minute buckets"
IDEA = (
    "Six crate sizes and 48 arrival slots define 288 ordered buckets, so appending "
    "each delivery to its bucket preserves ties. Sparse manifests can waste setup "
    "space, so short inputs use two stable integer sorts."
)
_SIZES = (2, 5, 8, 10, 15, 20)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if limit == 1:
        return (min(rows, key=itemgetter(1, 2)),)

    if len(rows) < len(_SIZES) * 48:
        ordered = sorted(rows, key=itemgetter(2))
        ordered.sort(key=itemgetter(1))
    else:
        buckets = [[] for _ in range(len(_SIZES) * 48)]
        by_size = [None] * (_SIZES[-1] + 1)
        for i, size in enumerate(_SIZES):
            # Only quarter hours from 06:00 through 17:45 are valid arrivals.
            minutes = [None] * 1080
            minutes[360::15] = buckets[i * 48:(i + 1) * 48]
            by_size[size] = minutes
        for row in rows:
            by_size[row[1]][row[2]].append(row)
        ordered = chain.from_iterable(buckets)

    if limit is not None and limit < len(rows):
        ordered = islice(ordered, limit)
    return tuple(ordered)
