"""Meter pulses moving through three pockets on a barn feed conveyor."""

from itertools import cycle


def _index(dose, duration, north):
    # The two discharge counters read the old outlet. Duration weights
    # the three pockets that are still on the chain during this interval.
    return (
        (0, 0, 0, 0, 0, 0, 0, 0, dose),
        (1, 0, 0, 0, 0, 0, 0, 0, 0),
        (0, 1, 0, 0, 0, 0, 0, 0, 0),
        (0, 0, 0, 1, 0, 0, 0, 0, dose),
        (0, 0, north, 0, 1, 0, 0, 0, 0),
        (0, 0, 1 - north, 0, 0, 1, 0, 0, 0),
        (duration, duration, duration, 0, 0, 0, 1, 0, 0),
        (0, 0, 0, 0, 0, 0, 0, 1, duration),
    )


def generate(seed, ticks):
    """Choose a repeating sequence of bunk sections and a metering recipe."""
    code, layout = divmod(seed, 4)
    code, north = divmod(code, 3)
    code, south = divmod(code, 3)
    code, pulse_rate = divmod(code, 4)
    _, travel = divmod(code, 3)
    per_stall = {"N": north + 1, "S": south + 2}
    pulse_rate += 3
    travel += 1

    # Each destination names the discharge side and its occupied stalls.
    stops = (
        (("N", 3), ("S", 5), ("N", 4), ("S", 6), ("N", 2)),
        (("S", 7), ("N", 4), ("N", 6), ("S", 3), ("N", 5), ("S", 4)),
        (("N", 5), ("N", 8), ("S", 4), ("S", 6), ("N", 3), ("S", 2), ("N", 7)),
        (("S", 4), ("N", 5), ("S", 6), ("N", 2), ("N", 3), ("S", 7), ("S", 5), ("N", 8)),
    )[layout]

    # Priming used the previous setting of two seconds per occupied stall.
    t0, t1, t2 = (2 * stalls for _, stalls in stops[:3])
    far, middle, near = t0 * pulse_rate, t1 * pulse_rate, t2 * pulse_rate
    exposure = far * (t1 + travel) + (far + middle) * (t2 + travel)
    elapsed = t0 + t1 + t2 + 3 * travel
    state = (near, middle, far, near + middle + far, 0, 0, exposure, elapsed)

    # The new pocket will be discharged exactly three indexes later.
    schedule = []
    for (side, _), (future, stalls) in zip(stops, stops[3:] + stops[:3]):
        seconds = per_stall[future] * stalls
        schedule.append(_index(seconds * pulse_rate, seconds + travel, int(side == "N")))
    return state, tuple(schedule), ticks


def direct(state, schedule, ticks):
    """Process each interval and then advance the conveyor by one pocket."""
    if not ticks:
        return state
    near, middle, far, metered, north, south, exposure, elapsed = state
    instructions = cycle((s[0][-1], s[7][-1], s[4][2]) for s in schedule)
    for _ in range(ticks):
        dose, duration, to_north = next(instructions)
        exposure += (near + middle + far) * duration
        elapsed += duration
        metered += dose
        if to_north:
            north += far
        else:
            south += far
        near, middle, far = dose, near, middle
    return near, middle, far, metered, north, south, exposure, elapsed
