"""Horizontal camera and subject coordinates at successive animation keyframes."""

from itertools import cycle, islice


def generate(seed, ticks):
    # Select integer cue parameters reproducibly from the seed alone.
    variant = 2 * abs(seed) + int(seed < 0)

    def bits(width):
        nonlocal variant
        variant = 48271 * variant + 23011
        return (variant >> 11) & ((1 << width) - 1)

    x, y = bits(12) - 2048, bits(12) - 2048
    state = (x, y, x + 384 + bits(8), y + bits(9) - 256)
    cues = []
    for _ in range(3 + 2 * bits(2)):
        dx, dy = 1 + bits(5), bits(4) - 8
        trim_x, trim_y = bits(3) - 4, bits(3) - 4
        # Move the subject, rotate the old camera offset a quarter turn
        # counterclockwise, then apply the artist's framing adjustments.
        cues.append((
            (1, 0, 0, 0, dx),
            (0, 1, 0, 0, dy),
            (1, 1, 0, -1, dx + trim_x),
            (-1, 1, 1, 0, dy + trim_y),
        ))
    return state, tuple(cues), ticks


def direct(state, schedule, ticks):
    x, y, camera_x, camera_y = state
    cues = ((a[4], b[4], c[4], d[4]) for a, b, c, d in schedule)
    for dx, dy, shift_x, shift_y in islice(cycle(cues), ticks):
        camera_x, camera_y = x + (y - camera_y) + shift_x, y + (camera_x - x) + shift_y
        x += dx
        y += dy
    return x, y, camera_x, camera_y
