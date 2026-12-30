from math import isqrt
from operator import itemgetter


TITLE = "Sampled variety cutoff and stable delivery day buckets"
IDEA = (
    "For short lists a sample suggests a variety cutoff, then seven delivery day "
    "buckets put lots in tie order before one stable variety sort. A low cutoff "
    "requires a second scan, and a common cutoff variety can admit many extra lots."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    n = len(rows)
    if limit == 1:
        return (min(rows, key=itemgetter(0, 1)),)
    if n < 32:
        return tuple(sorted(rows, key=itemgetter(0, 1))[:limit])

    # Fields 0 and 1 hold the variety code and day number from 1 to 7.
    days = [[], [], [], [], [], [], [], []]
    if limit is not None and n >= 128 and 3 * limit < n:
        sample = [rows[i][0] for i in range(0, n, isqrt(n))]
        sample.sort()
        target = (limit * len(sample) + n - 1) // n
        # Allow some slack above the requested quantile. Verify coverage below.
        cutoff = sample[min(len(sample) - 1, target + isqrt(4 * target))]
        for row in rows:
            if row[0] <= cutoff:
                days[row[1]].append(row)
        if sum(map(len, days)) < limit:
            # No variety occurs on both sides, so this cannot split a tie.
            for row in rows:
                if row[0] > cutoff:
                    days[row[1]].append(row)
    else:
        for row in rows:
            days[row[1]].append(row)

    ordered = days[1]
    for day in days[2:]:
        ordered.extend(day)
    ordered.sort(key=itemgetter(0))
    if limit is None or limit >= len(ordered):
        return tuple(ordered)
    return tuple(ordered[:limit])
