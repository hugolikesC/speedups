"""Star positions for one constellation. This module does no drawing or I/O."""

from math import cos, floor, pi, sin, sqrt, tau
from operator import index
from random import Random

__all__ = ["points"]


def _stream(i, phase, twist, rng):
    """Give each filament its own bend, off-center knot and possible fork."""
    inner = rng.uniform(.06, .19) if i < 2 else rng.uniform(.24, .49)
    outer = rng.uniform(.87, .98) if i < 2 else rng.uniform(.72, .94)
    bend = twist + rng.uniform(-.62, .62)
    bow = rng.uniform(-.36, .36)
    ripple = rng.uniform(-.10, .10)
    knot = rng.uniform(.32, .73)
    fork = rng.uniform(.49, .96) * rng.choice((-1, 1))

    def sample(depth, first):
        if first:
            t = (.91, knot, .37, knot)[i]
        elif rng.random() < .22:
            t = knot + .24 * (rng.random() - rng.random())
        else:
            t = rng.random()
        radius = inner + (outer - inner) * t
        angle = phase + bend * radius + bow * sin(pi * t) + ripple * sin(tau * t)
        branch = i != 1 and t > knot and rng.random() < .35
        if branch:
            angle += fork * ((t - knot) / (1 - knot)) ** 1.4

        # Place the spine first, then widen the stream around its knot.
        peak = max(0.0, 1 - 3.4 * abs(t - knot))
        spread = (.019 + .047 * peak) * (.65 + depth / 3.5)
        if rng.random() < .04:
            spread += .085
        x = radius * cos(angle) + rng.gauss(0.0, spread)
        y = radius * sin(angle) + rng.gauss(0.0, spread)
        # Keep a fork together in the returned traversal order.
        return (i, 2 - t if branch else t), x, y

    return sample


def _candidates(n, gap, rng):
    count = 3 if rng.random() < .6 else 4
    arcs = [rng.uniform(.53, 1.47) for _ in range(count)]
    phase = rng.uniform(0, tau)
    twist = rng.uniform(.70, 2.23) * rng.choice((-1, 1))
    streams = []
    angular_scale = tau / sum(arcs)
    for arc in arcs:
        streams.append(_stream(len(streams), phase, twist, rng))
        phase += angular_scale * arc
    weights = (*range(count), 0, 0, 1, 2)
    for j in range(16 * n):
        i = j if j < count else rng.choice(weights)
        yield streams[i](j / n, j < count)

    # Finite reserve for unlucky draws. An odd stride visits every cell once.
    # Its half-diagonal e <= gap/(16*sqrt(2)) is small enough that
    # (n-2)*(gap+e)^2 + (core+e)^2 < (1-e)^2. The exclusions cannot cover
    # all cell centers in the circle before we have the required count.
    side = 1 << int(32 / gap).bit_length()
    total = side * side
    stride = int(rng.random() * total) | 1
    for j in range(total):
        row, col = divmod(j * stride % total, side)
        yield (count, j), (2 * col + 1) / side - 1, (2 * row + 1) / side - 1


def points(n, seed):
    """Return n distinct float pairs in the unit circle, starting at (0, 0).

    Use a positive integer count and a random.Random seed. None selects seed 0.
    Centers are at least .94 / sqrt(n) apart. All other stars are at least
    .16 from the hub. Coordinates are unrounded. Time is O(n log n) including
    the final ordering along the streams. Auxiliary space is O(n).
    """
    n = index(n)
    if n < 1:
        raise ValueError("n must be positive")
    hub = (0.0, 0.0)
    if n == 1:
        return [hub]
    if isinstance(seed, float):
        seed = seed.hex()
    rng = Random(0 if seed is None else seed)
    gap = .94 / sqrt(n)
    core = max(.16, min(.68, 1.32 * gap))
    gap2, core2 = gap * gap, core * core
    grid = {}

    def place(x, y, retry=True):
        if not core2 <= x * x + y * y <= 1.0:
            return None
        # A cell has side gap, so only its eight neighbors can also conflict.
        i, j = floor(x / gap), floor(y / gap)
        for col in (i, i - 1, i + 1):
            for row in (j, j - 1, j + 1):
                for a, b in grid.get((col, row), ()):
                    dx, dy = x - a, y - b
                    d2 = dx * dx + dy * dy
                    if d2 < gap2:
                        if not retry or not d2:
                            return None
                        # Try the facing edge of the knot once, then recheck.
                        scale = gap * rng.uniform(1.0, 1.22) / sqrt(d2)
                        return place(a + dx * scale, b + dy * scale, False)
        point = (x, y)
        grid.setdefault((i, j), []).append(point)
        return point

    stars = []
    for order, x, y in _candidates(n, gap, rng):
        point = place(x, y)
        if point is not None:
            stars.append((order, point))
            if len(stars) == n - 1:
                return [hub] + [p for _, p in sorted(stars)]
    raise AssertionError("exhausted the unit circle")
