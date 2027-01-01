"""Count seconds when two rotating exhibit signs show the same label.

One sign advances every second. The other holds each label for the time
the first sign takes to tour all m labels. The offsets u and v are signed
seconds relative to the observation start.
"""


def total(n, a, b, m, u, v):
    return sum(((i + u) // a) % m == ((i + v) // b) % m for i in range(n))


def _before(x, m, delta):
    """Signed match count from slow clock coordinate zero up to x.

    Write x = q*m + j. In group q the slow sign shows q modulo m.
    The fast sign shows j - delta modulo m, with delta equal to the
    slow offset minus the fast offset. Each complete group has one hit
    at j = (q + delta) % m. At a cut inside a group, count that hit only
    if it precedes the cut. Floor division keeps the same rule for q < 0.
    """
    group, used = divmod(x, m)
    hit = (group + delta) % m
    return group + int(hit < used)


def examples():
    limit = 10**15
    million = 10**6
    wide = 10**12 + 39
    cases = [
        (0, 5, 1, 5, 1, -2),
        (1, 7, 1, 7, 1, 0),
        (1, 1, 7, 7, 1, 1),
        (64, 8, 1, 8, -16, 7),
        # Starting one second into a hold can lose or gain a match.
        (21, 7, 1, 7, 1, 1),
        (20, 1, 7, 7, 4, 1),
        (21, 1, 7, 7, 4, 1),
        (27, 9, 1, 9, -8, -3),
        (1999, 1, 37, 37, -109, -73),
        (limit, 11, 1, 11, -limit, limit),
        (limit - million, million, 1, million, 1 - limit, 1),
        (limit - million, 1, million, million, 0, 1 - limit),
        (700 * wide + 5, wide, 1, wide, wide + 1, 697 - wide),
        # With a hold as long as the window, two adjacent seconds can
        # match on opposite sides of the one slow update.
        (limit, limit, 1, limit, 1 - limit, 0),
        (limit - 1, limit, 1, limit, 1 - limit, 1),
        (limit, limit, 1, limit, 1 - limit, 1),
    ]
    rows = []
    for n, a, b, m, u, v in cases:
        slow, fast = (u, v) if a == m else (v, u)
        delta = slow - fast
        answer = _before(slow + n, m, delta) - _before(slow, m, delta)
        rows.append((n, a, b, m, u, v, answer))
    return rows
