"""Track vertical registration on a roll of label pages."""

from itertools import cycle, islice
from random import Random


def generate(seed, ticks):
    """Choose a stock pitch, a whole-dot feed sequence and a starting offset."""
    draw = Random(seed).getrandbits
    # Each extra motor dot advances four quarter-dots.
    fraction, extra = (
        (1, (0, 1, 0, 0)),
        (2, (0, 1)),
        (3, (1, 1, 0, 1)),
        (1, (1, 0, 0, 0)),
    )[draw(2)]
    if draw(1):
        extra = extra[::-1]
    whole = 200 + draw(9)
    pitch = 4 * whole + fraction
    print_top = 4 * (25 + draw(8))
    stock_top = print_top + draw(4) - 8
    state = (stock_top, print_top, 0)
    schedule = tuple(
        (
            (1, 0, 0, pitch),
            (0, 1, 0, 4 * (whole + dot)),
            (-1, 1, 1, 0),
        )
        for dot in extra
    )
    return state, schedule, ticks


def direct(state, schedule, ticks):
    """Record each page's signed offset before feeding the next page."""
    stock_top, print_top, offset_sum = state
    pitch = schedule[0][0][3]
    feeds = tuple(step[1][3] for step in schedule)
    for feed in islice(cycle(feeds), ticks):
        offset_sum += print_top - stock_top
        stock_top += pitch
        print_top += feed
    return stock_top, print_top, offset_sum
