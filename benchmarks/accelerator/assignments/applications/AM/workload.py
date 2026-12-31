"""Seat counts for two wings of a widening auditorium section."""

from random import Random


NAMES = ("left", "right", "add_left", "add_right", "placed_left", "placed_right")

SOURCE = """placed_left += left
placed_right += right
left += add_left
right += add_right
add_left, add_right = add_right, add_left"""


def generate(seed):
    """Start after a rectangular front section of zero to four rows."""
    rng = Random(seed)
    left = rng.randint(5, 16)
    right = left + rng.randint(-1, 1)
    front = rng.randint(0, 4)
    add_left, add_right = rng.choice(((1, 0), (0, 1), (2, 1), (1, 2)))
    return left, right, add_left, add_right, front * left, front * right


def direct(state, ticks):
    left, right, add_left, add_right, placed_left, placed_right = state
    for _ in range(ticks):
        placed_left += left
        placed_right += right
        left += add_left
        right += add_right
        add_left, add_right = add_right, add_left
    return left, right, add_left, add_right, placed_left, placed_right
