"""Two mug sizes sharing a cafe washer with interchangeable baskets."""

from itertools import cycle, islice


def _interval(regular, tall, rinse_r, rinse_t, fill):
    """At most one basket runs. Its positive rinse rate identifies the size."""
    run_r = int(rinse_r > 0)
    run_t = int(rinse_t > 0)
    hold_r = 1 - run_r
    hold_t = 1 - run_t
    water = fill + rinse_r * regular + rinse_t * tall
    # Clean shelf, dirty returns, drying basket, mug-minutes, milliliters.
    # Each pair lists regular mugs first and tall mugs second.
    return (
        (1, 0, 0, 0, 1, 0, 0, 0, -regular),
        (0, 1, 0, 0, 0, 1, 0, 0, -tall),
        (0, 0, hold_r, 0, 0, 0, 0, 0, hold_r * regular),
        (0, 0, 0, hold_t, 0, 0, 0, 0, hold_t * tall),
        (0, 0, run_r, 0, 0, 0, 0, 0, run_r * regular),
        (0, 0, 0, run_t, 0, 0, 0, 0, run_t * tall),
        (0, 0, 15, 15, 0, 0, 1, 0, 0),
        (0, 0, rinse_r, rinse_t, 0, 0, 0, 1, water),
    )


def generate(seed, ticks):
    """Make a service plan independent of the requested number of intervals."""
    mask = (1 << 64) - 1
    value = (0 if seed is None else seed) & mask

    def draw(width):
        nonlocal value
        value = (value * 6364136223846793005 + 1442695040888963407) & mask
        return (value * width) >> 64

    # The preceding interval washed tall mugs. Regular returns remain.
    waiting = 3 + draw(6)
    drying = 4 + draw(12)
    state = (32 + draw(17) - waiting, 20 + draw(13) - drying,
             waiting, 0, 0, drying, 0, 0)

    fill = 1800 + 100 * draw(8)
    rinse_r = 30 + 5 * draw(5)
    rinse_t = 55 + 5 * draw(5)
    schedule = []
    for _ in range(2 + draw(2)):
        # A spare interval between basket changes can handle another
        # regular batch or leave the machine available for other dishes.
        pattern = ((1, 2), (1, 0, 2), (1, 1, 2))[draw(3)]
        for basket in pattern:
            rush = draw(3)
            regular = 3 + rush + draw(4)
            tall = 1 + rush + draw(3)
            schedule.append(_interval(
                regular, tall,
                rinse_r if basket == 1 else 0,
                rinse_t if basket == 2 else 0,
                fill if basket else 0,
            ))
    return state, tuple(schedule), ticks


def direct(state, schedule, ticks):
    """Unload, serve, collect returns and run the scheduled basket literally."""
    if ticks == 0:
        return state
    clean_r, clean_t, dirty_r, dirty_t, rack_r, rack_t, wait, water = state
    intervals = (
        (-s[0][8], -s[1][8], s[7][2], s[7][3], s[7][8]) for s in schedule
    )
    for sell_r, sell_t, rate_r, rate_t, charge in islice(cycle(intervals), ticks):
        clean_r += rack_r - sell_r
        clean_t += rack_t - sell_t
        wait += 15 * (dirty_r + dirty_t)
        # The fixed charge already includes rinsing this interval's returns.
        water += charge + rate_r * dirty_r + rate_t * dirty_t
        dirty_r += sell_r
        dirty_t += sell_t
        if rate_r:
            rack_r, rack_t, dirty_r = dirty_r, 0, 0
        elif rate_t:
            rack_r, rack_t, dirty_t = 0, dirty_t, 0
        else:
            rack_r = rack_t = 0
    return clean_r, clean_t, dirty_r, dirty_t, rack_r, rack_t, wait, water
