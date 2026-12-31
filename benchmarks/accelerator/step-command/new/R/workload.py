"""Floor positions of two counter-rotating stage lights at successive cues."""

from itertools import cycle, islice
from random import Random


def _cue(start, end):
    x, y = start
    u, v = end
    # Subtract the old mark, turn each offset and add the new mark.
    return (
        (0, -1, 0, 0, u + y),
        (1, 0, 0, 0, v - x),
        (0, 0, 0, 1, u - y),
        (0, 0, -1, 0, v + x),
    )


def generate(seed, ticks):
    draw = Random(seed).getrandbits
    # All floor marks lie on a ten-millimetre grid.
    span = 1000 + 10 * draw(6)
    left = (-span, -500 - 10 * draw(5))
    rear = (10 * (draw(6) - 32), 500 + 10 * draw(5))
    right = (span, -500 - 10 * draw(5))
    x, y = left
    state = (x + 350 + 10 * draw(5), y + 10 * (draw(5) - 16),
             x + 10 * (draw(5) - 16), y + 900 + 10 * draw(5))
    schedule = (_cue(left, rear), _cue(rear, right), _cue(right, left))
    return state, schedule, ticks


def direct(state, schedule, ticks):
    ax, ay, bx, by = state
    offsets = tuple((r[4], s[4], t[4], u[4]) for r, s, t, u in schedule)
    for p, q, r, s in islice(cycle(offsets), ticks):
        ax, ay, bx, by = p - ay, q + ax, r + by, s - bx
    return ax, ay, bx, by
