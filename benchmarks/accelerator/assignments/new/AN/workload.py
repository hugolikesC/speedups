"""Horizontal scroll and its display-weighted total during a camera pan."""

from random import Random


NAMES = ("scroll", "advance", "ramp", "position_sum", "fields")
SOURCE = (
    "position_sum += 2 * scroll\n"
    "scroll += advance\n"
    "advance += ramp\n"
    "position_sum += 3 * scroll\n"
    "scroll += advance\n"
    "advance += ramp\n"
    "fields += 5"
)


def generate(seed):
    rng = Random(seed)
    scroll = rng.randint(-128 * 256, 128 * 256)
    advance = rng.randint(-12 * 256, 12 * 256)
    ramp = rng.randint(-3, 3)
    fields = 5 * rng.randrange(5)
    return scroll, advance, ramp, fields * scroll, fields


def direct(state, ticks):
    scroll, advance, ramp, position_sum, fields = state
    for _ in range(ticks):
        position_sum += 2 * scroll
        scroll += advance
        advance += ramp
        position_sum += 3 * scroll
        scroll += advance
        advance += ramp
        fields += 5
    return scroll, advance, ramp, position_sum, fields
