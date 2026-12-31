"""Camera image totals during a recirculating conveyor test."""

from itertools import cycle, islice
from random import Random


def generate(seed, ticks):
    """Load five trays and program a repeating sequence of camera settings."""
    bits = Random(0 if seed is None else seed).getrandbits
    loads = tuple(base + bits(2) for base in (2, 6, 10, 14, 18))
    state = loads + (0, 0)

    # Each setting specifies top and side images per part, then the number
    # of calibration frames each camera takes independently of its tray.
    settings = [(1, 1, 1), (2 + bits(1), 1, 0), (1, 2 + bits(1), 0)]
    for _ in range(bits(2)):
        settings.append((2 + bits(2), 2 + bits(2), 0))

    move = (
        (0, 0, 0, 0, 1, 0, 0, 0),
        (1, 0, 0, 0, 0, 0, 0, 0),
        (0, 1, 0, 0, 0, 0, 0, 0),
        (0, 0, 1, 0, 0, 0, 0, 0),
        (0, 0, 0, 1, 0, 0, 0, 0),
    )
    schedule = tuple(
        move + (
            (top, 0, 0, 0, 0, 1, 0, calibration),
            (0, 0, side, 0, 0, 0, 1, calibration),
        )
        for top, side, calibration in settings
    )
    return state, schedule, ticks


def direct(state, schedule, ticks):
    """Capture the images at positions zero and two before each advance."""
    a, b, c, d, e, top_images, side_images = state
    for step in islice(cycle(schedule), ticks):
        top, side = step[5], step[6]
        top_images += top[0] * a + top[7]
        side_images += side[2] * c + side[7]
        a, b, c, d, e = e, a, b, c, d
    return a, b, c, d, e, top_images, side_images
