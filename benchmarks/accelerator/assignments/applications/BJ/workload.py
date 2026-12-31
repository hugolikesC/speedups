"""Track the clearances of two moving guides around a centred carton blank."""

from random import Random


NAMES = ("left", "right", "shift", "spread", "ramp", "half_width", "left_total", "right_total")

SOURCE = """spread, left, right = spread + ramp, left + shift - spread, right + shift + spread
left_total -= half_width + left
right_total += right - half_width"""


def generate(seed):
    """Return a new alignment pass with distances in micrometres."""
    rng = Random(seed)
    half_width = 500 * rng.randint(160, 900)
    left = -half_width - rng.randint(250, 2000)
    right = half_width + rng.randint(250, 2000)
    shift = rng.randint(-8, 8)
    spread = rng.randint(-15, 20)
    ramp = rng.randint(-2, 2)
    return left, right, shift, spread, ramp, half_width, 0, 0


def direct(state, ticks):
    left, right, shift, spread, ramp, half_width, left_total, right_total = state
    for _ in range(ticks):
        spread, left, right = spread + ramp, left + shift - spread, right + shift + spread
        left_total -= half_width + left
        right_total += right - half_width
    return left, right, shift, spread, ramp, half_width, left_total, right_total
