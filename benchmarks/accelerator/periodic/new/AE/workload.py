"""Raster accounting for two scrolling bands on a triple-buffered panel."""

from random import Random


def generate(seed, ticks):
    bits = Random(seed).getrandbits
    top = 40 + 4 * bits(3)
    bottom = 96 - top
    upper = 1 + bits(1)
    lower = 1 + bits(1)
    phase_a = bits(1)
    phase_b = (bits(32) * 5) >> 32

    # The upper band advances one extra pixel every other frame. The
    # lower band moves the other way with two extra pixels in five frames.
    speeds = (0, 1, 0, 0, 1)
    shifts = tuple((upper + ((t + phase_a) % 2),
                    -lower - speeds[(t + phase_b) % 5]) for t in range(10))

    # The three buffers start fully populated at consecutive source origins.
    x = 1000 + bits(15)
    y = -1000 - bits(15)
    px, py = x - shifts[-1][0], y - shifts[-1][1]
    ox, oy = px - shifts[-2][0], py - shifts[-2][1]
    state = (x, y, px, py, ox, oy, 3 * 1024 * 96)
    schedule = tuple((
        (1, 0, 0, 0, 0, 0, 0, dx),
        (0, 1, 0, 0, 0, 0, 0, dy),
        (1, 0, 0, 0, 0, 0, 0, 0),
        (0, 1, 0, 0, 0, 0, 0, 0),
        (0, 0, 1, 0, 0, 0, 0, 0),
        (0, 0, 0, 1, 0, 0, 0, 0),
        (top, -bottom, 0, 0, -top, bottom, 1, top * dx - bottom * dy),
    ) for dx, dy in shifts)
    return state, schedule, ticks


def direct(state, schedule, ticks):
    """Process each refresh and charge the newly exposed pixel columns."""
    if not ticks:
        return state
    x, y, px, py, ox, oy, drawn = state
    top, bottom = schedule[0][6][0], schedule[0][6][5]
    shifts = tuple((step[0][-1], step[1][-1]) for step in schedule)
    length = len(shifts)
    for t in range(ticks):
        dx, dy = shifts[t % length]
        nx, ny = x + dx, y + dy
        drawn += (nx - ox) * top + (oy - ny) * bottom
        ox, oy, px, py, x, y = px, py, x, y, nx, ny
    return x, y, px, py, ox, oy, drawn
