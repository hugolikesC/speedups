"""Count seconds when two signs show the same slide from a repeating playlist.

The first sign advances each second. The second holds each slide for one or
more full turns of the first sign. Signed offsets set their local clocks at
the start of the observation, and both playlists loop through negative time.
"""


def total(n, a, b, m, u, v):
    return sum(((i + u) // a) % m == ((i + v) // b) % m for i in range(n))


def _edge(start, length, b, m, u, v):
    # The slow sign holds one slide throughout this piece. Each complete
    # fast turn hits it once. The remaining seconds start at the same phase.
    turns, spare = divmod(length, m)
    slow = (start + v) // b
    wait = (slow - start - u) % m
    return turns + int(wait < spare)


def _matches(n, b, m, u, v):
    # The next aligned start satisfies (i + v) % b == 0, even for v < 0.
    # Clip the first piece when the observation ends before that boundary.
    head = min(n, (-v) % b)
    blocks, tail = divmod(n - head, b)
    # Since m divides b, each complete slow block gives exactly b // m hits.
    return (
        _edge(0, head, b, m, u, v)
        + blocks * (b // m)
        + _edge(n - tail, tail, b, m, u, v)
    )


def examples():
    # Columns are duration, slow hold, playlist length and the two offsets.
    schedules = [
        (0, 12, 4, -1, -3),
        (1, 5, 5, -1, -1),
        (1, 5, 5, -5, -1),
        # Both signs advance together at second 14. Seconds 13 and 14 match.
        (13, 15, 5, -14, -14),
        (14, 15, 5, -14, -14),
        (15, 15, 5, -14, -14),
        (157, 21, 7, -38, -63),
        (1999, 864, 48, -765, -12345),
        (10**12 + 51, 900000, 30, -91301, -17),
        (10**14 + 3, 101, 101, 5, -(10**15)),
        (10**15, 12, 4, 1 - 10**15, -(10**15)),
        (10**15 - 37, 63, 1, -8, -9),
        # Both boundaries align with slow slide changes.
        (10**15 - 1, 999, 37, -83, -999 * 1234567),
        (10**15 - 3, 6 * 10**14, 2 * 10**14, -73, -(4 * 10**14)),
        # A full turn here has a single hit on its very last second.
        (10**15 - 1, 10**15, 10**15, -(10**15), -(10**15)),
        (10**15, 10**15, 10**15, -(10**15), -(10**15)),
    ]
    return [
        (n, 1, b, m, u, v, _matches(n, b, m, u, v))
        for n, b, m, u, v in schedules
    ]
