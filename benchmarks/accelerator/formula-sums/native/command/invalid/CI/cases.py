"""A planner tries to omit a seam or combine alternative regions on a grid.

Each two-dimensional sum uses one forbidden filter token. The grid accepts
neither a not-equal comparison nor a choice between bounds using or.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    guards = (
        "x != seam",
        "seam != y",
        "x - y != -seam",
        "2 * x + y != seam + 1",
        "x != y and y < seam",
        "x >= 1 and x + y != seam",
        "x <= seam and y != x + 1 and y > 0",
        "y == seam and x + y >= 3 and x != seam",
        "x < seam or y < seam",
        "x == seam or y == seam",
        "x - y < -seam or x - y > seam",
        "2 * x >= y + seam or x + 2 * y <= seam",
        "x > seam or y >= x and y < 9",
        "x >= 2 and y <= seam or x == 0",
        "x + y == seam or x + y == seam + 1",
        "x < 3 and y < seam or y < 3 and x < seam",
    )
    for i, guard in enumerate(guards):
        n = 0 if i == 7 else rng.randint(5, 30)
        h = 0 if i == 15 else rng.randint(5, 30)
        params = {
            "n": n,
            "h": h,
            "seam": rng.randint(1, 8),
            "price": rng.randint(2, 15),
        }
        source = (
            "sum(price * (x + 1) * (y + 1) "
            f"for x in range(n) for y in range(h) if {guard})"
        )
        yield source, params
