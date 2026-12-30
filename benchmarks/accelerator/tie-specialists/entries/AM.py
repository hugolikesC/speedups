from math import isqrt
from operator import itemgetter


TITLE = "Verified lake level cutoff and stable integer sorts"
IDEA = (
    "A spaced sample suggests a level cutoff, and keeping every reading at or "
    "below it preserves all contenders when enough survive. An unrepresentative "
    "sample or many ties can leave a full sort after the scan."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if limit == 1:
        best = rows[0]
        level = best[1]
        for row in rows:
            if row[1] <= level and (row[1] < level or row[0] < best[0]):
                best = row
                level = row[1]
        return (best,)

    n = len(rows)
    level_key = itemgetter(1)
    if n >= 64 and limit is not None and limit <= n // 8:
        stride = isqrt(n) // 3
        sample = sorted(map(level_key, rows[::stride]))
        # Allow slack above the expected number of winners in the sample.
        index = min(limit - 1, len(sample) - 1, 2 + 2 * limit // stride)
        cutoff = sample[index]
        candidates = [row for row in rows if row[1] <= cutoff]
        if len(candidates) < limit:
            if limit <= len(sample):
                # The sample alone supplies enough rows at this wider bound.
                cutoff = sample[limit - 1]
                candidates = [row for row in rows if row[1] <= cutoff]
            else:
                candidates = list(rows)
    else:
        candidates = list(rows)

    # Sorting the secondary field first preserves input order on exact ties.
    candidates.sort(key=itemgetter(0))
    candidates.sort(key=level_key)
    if limit is None or limit >= len(candidates):
        return tuple(candidates)
    return tuple(candidates[:limit])
