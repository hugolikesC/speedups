"""Integer forward differences for a two-axis camera ease."""

from random import Random


NAMES = ("x", "dx", "ax", "jx", "y", "dy", "ay", "jy")
SOURCE = "x, dx, ax = x + dx, dx + ax, ax + jx\ny, dy, ay = y + dy, dy + ay, ay + jy"


def generate(seed):
    """Choose a duration and a straight camera move on a 1/1024 pixel grid."""
    rng = Random(seed)
    duration = 4 * rng.randint(4, 12)
    stride = duration**3

    def axis(origin_limit, shortest, longest):
        origin = 1024 * rng.randint(-origin_limit, origin_limit)
        # The endpoint displacement is scale * duration**3 grid units.
        minimum = (1024 * shortest + stride - 1) // stride
        maximum = 1024 * longest // stride
        scale = rng.randint(minimum, maximum)
        if rng.getrandbits(1):
            scale = -scale
        # Initial differences of origin + scale * t*t * (3*duration - 2*t).
        return (origin, scale * (3*duration - 2), scale * (6*duration - 12), -12*scale)

    return axis(640, 64, 512) + axis(360, 8, 256)


def direct(state, ticks):
    x, dx, ax, jx, y, dy, ay, jy = state
    for _ in range(ticks):
        x, dx, ax = x + dx, dx + ax, ax + jx
        y, dy, ay = y + dy, dy + ay, ay + jy
    return x, dx, ax, jx, y, dy, ay, jy
