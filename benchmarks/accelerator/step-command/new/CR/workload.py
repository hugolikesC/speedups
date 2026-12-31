"""Mass dispatched and load carried by a three-position indexing conveyor."""


def _advance(incoming, seconds):
    # Positions run from infeed to discharge. Both totals read the old belt.
    return (
        (0, 0, 0, 0, 0, incoming),
        (1, 0, 0, 0, 0, 0),
        (0, 1, 0, 0, 0, 0),
        (0, 0, 1, 1, 0, 0),
        (seconds, seconds, seconds, 0, 1, 0),
    )


def generate(seed, ticks):
    """Choose a synthetic packing batch independently of the run length."""
    code = 10007 * seed
    padding = code & 127
    fill = (code >> 7) & 255
    delay = (code >> 15) & 1
    state = (900 + padding, 1600 + fill, 2500 + 2 * fill, 0, 0)
    schedule = (
        _advance(850 + padding + fill, 2),
        _advance(1800 + 2 * padding + fill, 4),
        _advance(4000 + 2 * padding + 3 * fill, 6 + delay),
        _advance(1200 + padding + 2 * fill, 3),
    )
    return state, schedule, ticks


def direct(state, schedule, ticks):
    infeed, middle, discharge, shipped, load_time = state
    deliveries = tuple((step[0][-1], step[4][0]) for step in schedule)
    period = len(deliveries)
    phase = 0
    for _ in range(ticks):
        incoming, seconds = deliveries[phase]
        load_time += seconds * (infeed + middle + discharge)
        shipped += discharge
        infeed, middle, discharge = incoming, infeed, middle
        phase += 1
        if phase == period:
            phase = 0
    return infeed, middle, discharge, shipped, load_time
