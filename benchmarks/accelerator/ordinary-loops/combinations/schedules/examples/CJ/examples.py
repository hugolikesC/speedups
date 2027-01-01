"""Count seconds when two information boards show the same slide.

Both boards cycle through five slides. The first changes slides every
four seconds and the second every six. Their cycles last 20 and 30
seconds, so the pair repeats every 60 seconds. Each example pairs small
offsets with much larger ones that preserve both starting phases.
"""


def total(n, a, b, m, u, v):
    return sum(((i + u) // a) % m == ((i + v) // b) % m for i in range(n))


def _overlaps(n, u, v):
    # For each slide, intersect its four- and six-second display intervals
    # in [0, 60). Include intervals already in progress at second zero.
    # Each matching second belongs to exactly one such intersection.
    # Count it once per full cycle and again if it falls inside the tail.
    repeats, tail = divmod(n, 60)
    seconds = 0
    for slide in range(5):
        first = (4 * slide - u) % 20
        second = (6 * slide - v) % 30
        for left in range(first - 20, 60, 20):
            for right in range(second - 30, 60, 30):
                start = max(left, right, 0)
                stop = min(left + 4, right + 6, 60)
                if start < stop:
                    seconds += repeats * (stop - start)
                    seconds += max(0, min(stop, tail) - start)
    return seconds


def examples():
    limit = 10**15
    whole = limit - limit % 60
    windows = (
        (0, -1, 0, 1),
        (1, -1, 0, -1),
        (2, -1, 0, 1),
        (61, 0, -10, 1),
        (whole - 1, -1, -1, 1),
        (whole, -1, -1, -1),
        (whole + 1, -1, -1, 1),
        (limit, 0, 10, -1),
    )
    rows = []
    for n, u, v, sign in windows:
        answer = _overlaps(n, u, v)
        rows.append((n, 4, 6, 5, u, v, answer))
        # Moving the origin by a whole board cycle changes the slide
        # quotient by five, including when the resulting offset is negative.
        far_u = sign * (limit - (limit - sign * u) % 20)
        far_v = -sign * (limit - (limit + sign * v) % 30)
        rows.append((n, 4, 6, 5, far_u, far_v, answer))
    return rows
