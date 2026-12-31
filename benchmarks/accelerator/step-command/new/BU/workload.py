"""Material consumption and output for an assembly line making drawer slides."""

from itertools import cycle, islice


def _feed(small, large, short_mm, long_mm):
    # The incoming order replaces the tray at assembly. Packing receives
    # the tray just assembled. Both stations work from the old state.
    return (
        (0, 0, 0, 0, 0, 0, small),
        (0, 0, 0, 0, 0, 0, large),
        (1, 1, 0, 0, 0, 0, 0),
        (short_mm, long_mm, 0, 1, 0, 0, 0),
        (6, 8, 0, 0, 1, 0, 0),
        (0, 0, 1, 0, 0, 1, 0),
    )


def generate(seed, ticks):
    """Select the rail sizes, tray mix and opening ledger from integer digits."""
    code = seed * 15485863
    code, extra = divmod(code, 5)
    code, size = divmod(code, 4)
    code, gap = divmod(code, 3)
    code, more_small = divmod(code, 4)
    code, more_large = divmod(code, 4)
    code, prior_small = divmod(code, 79)
    _, prior_large = divmod(code, 83)
    short_mm = 2 * (250 + 50 * size)
    long_mm = short_mm + 2 * (100 + 50 * gap)
    mix = ((8, 2), (3, 6), (7, 5), (4, 7), (5, 3), (9, 4), (6, 8))
    trays = tuple((small + more_small, large + more_large)
                  for small, large in mix[:3 + extra])
    schedule = tuple(_feed(small, large, short_mm, long_mm) for small, large in trays)

    # The tray at packing already consumed materials. The tray at assembly
    # has yet to consume them. Earlier packed units came from this same line.
    packed_small, packed_large = 12 + prior_small, 8 + prior_large
    waiting_small, waiting_large = trays[-2]
    built_small = packed_small + waiting_small
    built_large = packed_large + waiting_large
    state = (
        trays[-1][0], trays[-1][1], waiting_small + waiting_large,
        built_small * short_mm + built_large * long_mm,
        6 * built_small + 8 * built_large,
        packed_small + packed_large,
    )
    return state, schedule, ticks


def direct(state, schedule, ticks):
    """Record completed work at both stations on each line advance."""
    if not ticks:
        return state
    small, large, waiting, rail_mm, screws, packed = state
    short_mm, long_mm = schedule[0][3][:2]
    small_screws, large_screws = schedule[0][4][:2]
    orders = ((step[0][-1], step[1][-1]) for step in schedule)
    for incoming_small, incoming_large in islice(cycle(orders), ticks):
        rail_mm += short_mm * small + long_mm * large
        screws += small_screws * small + large_screws * large
        packed += waiting
        small, large, waiting = incoming_small, incoming_large, small + large
    return small, large, waiting, rail_mm, screws, packed
