from math import isqrt
from operator import itemgetter


TITLE = "Verified scene cutoff with stable field sorts"
IDEA = (
    "For short prefixes, spaced scene numbers suggest a cutoff, and a count confirms "
    "that enough shots qualify before any later scenes are excluded. Stable sorts by "
    "shot code then scene preserve tied takes, but a skewed sample can leave a full sort."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if limit == 1:
        return (min(rows, key=itemgetter(0, 1)),)

    n = len(rows)
    k = n if limit is None else min(n, limit)
    scene = itemgetter(0)
    if n >= 32 and 4 * k <= n:
        step = isqrt(n)
        sample = sorted(map(scene, rows[::step]))
        # Aim to keep about twice the requested prefix, with a whole
        # boundary scene. Only the actual count authorizes exclusion.
        target = 2 * ((k + step - 1) // step)
        cutoff = sample[min(target, len(sample) - 1)]
        candidates = [row for row in rows if row[0] <= cutoff]
        if len(candidates) < k:
            candidates = list(rows)
    else:
        candidates = list(rows)

    # Each pass preserves the order of equal keys from the preceding pass.
    candidates.sort(key=itemgetter(1))
    candidates.sort(key=scene)
    if len(candidates) == k:
        return tuple(candidates)
    return tuple(candidates[:k])
