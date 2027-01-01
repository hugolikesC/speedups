"""Count seconds when two rotating production displays show the same stage.

Each screen cycles through m stages in order, holding a stage for a or b
seconds. Signed offsets give the starting position of each screen in its
schedule. The observation stops just before second n.
"""

from math import lcm


def total(n, a, b, m, u, v):
    return sum(((i + u) // a) % m == ((i + v) // b) % m for i in range(n))


def _display(hold, stages, offset, period):
    # Write out one rotation, then shift it and repeat to fill the joint
    # period. Modulo a full rotation also handles a negative starting time.
    strip = [stage for stage in range(stages) for _ in range(hold)]
    cut = offset % len(strip)
    return (strip[cut:] + strip[:cut]) * (period // len(strip))


def examples():
    rows = [(0, 2, 3, 3, 1, 2, 0)]
    for a, b, m, u, v, turns in (
        (2, 3, 3, 1, 2, 1),
        (2, 3, 4, -2, -1, 42),
        (4, 6, 5, 4, 1, 10**13),
        (3, 5, 4, 7, -1, 10**10 + 7),
        (1, 3, 3, -(10**15), 10**15 - 2, (10**15 - 1) // 9),
    ):
        period = lcm(a * m, b * m)
        left = _display(a, m, u, period)
        right = _display(b, m, v, period)
        hits = [int(x == y) for x, y in zip(left, right)]

        # Either side of a complete set of rotations, only the final
        # second of the last period or the first of the next one changes.
        n = turns * period
        count = turns * sum(hits)
        rows.append((n - 1, a, b, m, u, v, count - hits[-1]))
        rows.append((n, a, b, m, u, v, count))
        rows.append((n + 1, a, b, m, u, v, count + hits[0]))
    return rows
