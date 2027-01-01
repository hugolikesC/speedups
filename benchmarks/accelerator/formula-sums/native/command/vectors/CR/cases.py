"""Grid sums along lines, at isolated points and just outside the grid.

Clipping can leave a single row or corner. Opposing inequalities can
describe the same line as an equality. Shifting an intersection by half a
cell can remove its only integer point, even when the lines still meet.
"""

from random import Random


_EDGES = (
    "x + y == 0",
    "x == 0 and y > 0",
    "y == 0 and x < n",
    "x + y <= 0",
    "x <= 0 and x >= 0",
    "y == h - 1",
    "x > n - 2 and y > h - 2",
    "x - y == n - h",
    "x == n and y <= h - 1",
    "x + 1 == n and y + 1 == h",
    "x - y == 0 and y - x > 0",
)

_SHIFTED = (
    "x == u and y == v",
    "x <= u and y <= v and x + y >= u + v",
    "x >= u and y >= v and x + y < u + v",
    "x > u - 1 and x < u + 1 and y < v + 1 and y > v - 1",
    "x + y == u + v and x - y == u - v",
    "x + y == u + v + 1 and x - y == u - v",
    "x == u and y >= v",
    "y == v and x < u",
    "2 * x + 3 * y == 2 * u + 3 * v",
    "2 * x + 4 * y == 2 * u + 4 * v + 1",
    "x - 2 * y >= u - 2 * v and 2 * x - 4 * y <= 2 * u - 4 * v",
    "3 * x + y == 3 * u + v and x + 4 * y == u + 4 * v",
    "x == u and 2 * y > 2 * v and 2 * y < 2 * v + 2",
    "97 * x + 98 * y == 97 * u + 98 * v and 98 * x + 99 * y == 98 * u + 99 * v",
    "4 * x - 5 * y == 4 * u - 5 * v and x >= u and x < u + 5",
    "x >= u and x <= u and y <= v and y >= v and x + y <= u + v and x - y >= u - v",
    "2 * x - 3 * y >= 2 * u - 3 * v and x + y >= u + v "
    "and 3 * x - 2 * y <= 3 * u - 2 * v",
    "2 * x - 3 * y > 2 * u - 3 * v and x + y >= u + v "
    "and 3 * x - 2 * y <= 3 * u - 2 * v",
    "2 * x + 2 * y >= 2 * u + 2 * v + 1 and 2 * x + 2 * y <= 2 * u + 2 * v + 1",
    "y + u - x == v and x - u == y - v and x + y < u + v",
)

_AMOUNTS = (
    "c + x + y", "c * (x + 1) * (y + 1)", "x**2 - c * y + 5",
    "(x - y)**3 + c", "c * (2 * x + y + 1)**2",
    "c * (x + 1)**2 * (y + 1)", "c + (x + 2 * y + 1)**3",
    "c * (y + 1)**3 - 2 * x * y",
)


def cases(seed):
    rng = Random(seed)
    thin = ((0, 0), (0, 13), (17, 0), (1, 1), (1, 27), (23, 1))
    for large in (False, True):
        for i, guard in enumerate(_EDGES + _SHIFTED):
            if large:
                n = 10**15 if i % 3 == 0 else rng.randint(10**12, 10**15)
                h = 10**15 if i % 4 == 0 else rng.randint(10**12, 10**15)
            elif i < len(thin):
                n, h = thin[i]
            else:
                n, h = rng.randint(8, 80), rng.randint(8, 80)
            params = {"n": n, "h": h, "c": rng.randint(2, 19)}
            if i >= len(_EDGES):
                # Leave room for the coefficients of the nearly parallel lines.
                params["u"] = rng.randint(1, min(n - 2, 10**12))
                params["v"] = rng.randint(1, min(h - 2, 10**12))
            amount = _AMOUNTS[(i + 3 * large) % len(_AMOUNTS)]
            yield f"sum({amount} for x in range(n) for y in range(h) if {guard})", params
