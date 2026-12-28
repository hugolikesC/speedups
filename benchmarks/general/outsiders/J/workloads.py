"""Worker allocation curves for a bulk data import service."""

from bisect import bisect_left
from random import Random


def label():
    return ("Import throughput after recalibrating nearby worker counts",
            "Capacity reviews across all worker pools during a storage migration")


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    def observation(workers, capacity, half):
        # Integer rows per planning interval with up to 1% variation.
        return workers * capacity * (990 + pick(21)) // ((workers + half) * 1000)

    def table(capacity, half):
        return tuple(observation(k, capacity, half) for k in range(97))

    rate, half = 28000 + pick(9000), 12 + pick(12)
    initial = table(rate, half)
    reviews = []
    for _ in range(18):
        width = 2 + pick(4)
        start = 1 + pick(97 - width)
        batch = [(k, observation(k, rate, half)) for k in range(start, start + width)]
        if pick(6) == 0:
            k = start + pick(width)
            batch.append((k, observation(k, rate, half)))  # Final repeat reading wins.
        reviews.append(tuple(batch))
    ordinary = ("profile", initial, tuple(reviews))

    rate, half = 31000 + pick(8000), 14 + pick(10)
    initial = table(rate, half)
    reviews = []
    for capacity, knee in ((9 * rate // 10, half + 4),
                           (3 * rate // 4, half + 7),
                           (6 * rate // 5, half + 3)):
        # Five stratified checks followed by full calibration at each stage.
        for _ in range(5):
            positions = (base + pick(16) for base in range(1, 97, 16))
            reviews.append(tuple((k, observation(k, capacity, knee)) for k in positions))
        reviews.append(tuple((k, observation(k, capacity, knee)) for k in range(1, 97)))
    return {"ordinary": ordinary, "adverse": ("profile", initial, tuple(reviews))}


def _push(chain, point):
    x, y = point
    while len(chain) >= 2:
        a, u = chain[-2]
        b, v = chain[-1]
        if (v - u) * (x - a) > (y - u) * (b - a):
            break
        chain.pop()
    chain.append(point)


def _splice(rows, old, start, stop):
    """Rebuild a half-open edit band, expanding only at falling vertices."""
    left = bisect_left(old, (start,))
    right = bisect_left(old, (stop,))
    if left == right:
        # No old vertex in this band. Test one chord for the entire patch.
        a, u = old[left - 1]
        b, v = old[right]
        for i in range(start, stop):
            if (rows[i] - u) * (b - a) > (v - u) * (i - a):
                break
        else:
            return old
    else:
        # An outer chord may cease to cover samples outside the edited band.
        i, y = old[left]
        if left and rows[i] < y:
            start = old[left - 1][0] + 1
        i, y = old[right - 1]
        if right < len(old) and rows[i] < y:
            stop = old[right][0]

    chain = list(old[:left])
    for i in range(start, stop):
        _push(chain, (i, rows[i]))
    for j in range(right, len(old)):
        _push(chain, old[j])
        if j > right and chain[-2] == old[j - 1]:
            # Two consecutive suffix vertices survived. The remaining
            # slopes were strictly decreasing and still follow this chord.
            return tuple(chain) + old[j + 1:]
    return tuple(chain)


def special(payload):
    """Return the complete upper envelope at startup and after every batch."""
    kind, initial, batches = payload
    if kind != "profile":
        raise ValueError("expected a profile")
    rows = list(initial)
    n = len(rows)
    chain = []
    for point in enumerate(rows):
        _push(chain, point)
    hull = tuple(chain)
    history = [hull]
    for batch in batches:
        start, stop = n, 0
        for i, value in batch:
            if i < 0:
                i += n
            if rows[i] != value:
                rows[i] = value
                if i < start:
                    start = i
                if i >= stop:
                    stop = i + 1
        if start < stop:
            hull = _splice(rows, hull, start, stop)
        history.append(hull)
    return tuple(history)
