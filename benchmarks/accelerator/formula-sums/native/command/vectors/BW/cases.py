"""Alignment scores for two rulers with slightly different tick spacing.

The rulers point in the same or opposite directions. A strip is narrower
than one tick, so rounding an edge can add or lose a whole row of marks.
The cases include exact contact and an open gap between consecutive integer
offsets where no pair of marks can fit.
"""

from random import Random


_RISING = (
    "d <= a * x - b * y and a * x - b * y <= d + 1",
    "a * x > b * y + d - 1 and a * x < b * y + d + 1",
    "a * x <= b * y + d and a * x + 2 > b * y + d and x <= y",
    "a * x == b * y + d",
)
_FALLING = (
    "a * x + b * y >= d and a * x + b * y < d + 2",
    "d - 1 < b * y + a * x and b * y + a * x <= d + 1 and x <= y",
    "a * x > d - b * y and a * x < d + 1 - b * y",
    "a * x + b * y <= d + 1 and d - 1 <= a * x + b * y and y <= x",
)
_SCORES = (
    "1",
    "x + y + 1",
    "(x - y)**2 + 1",
    "(2 * x + 1) * (3 * y + 2)",
    "(x + y) * (x - y)**2",
    "x**3 - y**3 + 2 * y",
)


def cases(seed):
    rng = Random(seed)
    for j, guard in enumerate(_RISING + _FALLING):
        for i, score in enumerate(_SCORES):
            b = rng.randint(9, 36)
            a = b + rng.choice((-1, 1))
            falling = j >= len(_RISING)
            if (i + j) % 2:
                limit = (10**15 - 4) // (a + b) if falling else 10**15
                n, h = limit, rng.randint(limit // 2, limit)
            else:
                n, h = rng.randint(25, 80), rng.randint(25, 80)
                if (j, i) == (0, 0):
                    n = 0
                elif (j, i) == (1, 1):
                    n = h = 1

            # Put a boundary through equal indices near the start, middle
            # or far edge. Reserve space for the small strictness offsets.
            last = min(10**15 - 4, max(0, min(n, h) - 1))
            tick = (0, last // 2, last)[i // 2]
            d = (a + b if falling else a - b) * tick
            weight = rng.randint(1, 9)
            source = f"sum({weight} * ({score}) for x in range(n) for y in range(h) if {guard})"
            yield source, {"n": n, "h": h, "a": a, "b": b, "d": d}
