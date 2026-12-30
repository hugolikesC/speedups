from math import isqrt
from operator import itemgetter


TITLE = "Verified star cutoff for campaign unlocks"
IDEA = (
    "Starting at the smallest sampled star count, try one three-star tier per "
    "requested place and keep every row through the cutoff, including ties. "
    "Sparse tiers may require a second scan using the sample's kth smallest "
    "star count."
)


def _priority(row):
    # Difficulties 1 through 3 occupy disjoint ranges for different star counts.
    return 3 * row[2] + row[3]


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    n = len(rows)
    if limit is None or limit >= n:
        return tuple(sorted(rows, key=_priority))

    stride = isqrt(n // limit)
    if stride == 1:
        return tuple(sorted(rows, key=_priority)[:limit])

    sample = rows[::stride]
    stars = itemgetter(2)
    cutoff = min(map(stars, sample)) + 3 * (limit - 1)
    # Omitted rows rank strictly after every survivor, regardless of difficulty.
    kept = [row for row in rows if row[2] <= cutoff]
    if len(kept) < limit:
        # The stride is at most n // limit, so the sample contains enough rows.
        cutoff = sorted(map(stars, sample))[limit - 1]
        kept = [row for row in rows if row[2] <= cutoff]

    if limit == 1:
        return (min(kept, key=_priority),)
    kept.sort(key=_priority)
    return tuple(kept[:limit])
