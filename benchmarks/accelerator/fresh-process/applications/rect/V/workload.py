"""Warehouse stock movements and repeated reviews of short scanner uploads."""

from random import Random


def generate(seed, n, q):
    rng = Random(seed)
    rows = []
    uploads = []
    while len(rows) < n:
        start = len(rows)
        stop = min(n, start + rng.randrange(8, 25))
        # Each bay contains two consecutive aisles.
        bay = 1 + 2 * rng.randrange(4)
        focus = bay + rng.randrange(2)
        uploads.append((start, stop, bay, focus))
        for _ in range(start, stop):
            source = rng.randrange(10)
            if source < 5:
                aisle = focus
            elif source < 8:
                aisle = bay + rng.randrange(2)
            else:
                aisle = rng.randrange(1, 9)
            if rng.randrange(5) == 0:
                units = rng.choice((6, 12, 24))
            else:
                units = -rng.randrange(1, 7)
            rows.append((aisle, units))

    requests = []
    while len(requests) < q:
        left, right, bay, focus = rng.choice(uploads)
        aisle_view = (left, right, focus, focus + 1)
        requests.append(aisle_view)
        for _ in range(min(q - len(requests), rng.randrange(2, 6))):
            view = rng.randrange(20)
            if view < 8:
                request = aisle_view
            elif view < 14:
                request = (left, right, bay, bay + 2)
            elif view < 18:
                request = (left, right, 1, 9)
            elif view == 18:
                # A poll just after this upload has no new rows.
                request = (right, right, 1, 9)
            else:
                # Independently edited bounds can coincide or cross.
                request = (left, right, rng.randrange(1, 10), rng.randrange(1, 10))
            requests.append(request)
    return tuple(rows), tuple(requests)
