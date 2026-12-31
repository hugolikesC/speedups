"""Cut standard spacers from two bins of wood offcuts."""


def generate(seed, ticks):
    """Select a cutting setup and four recurring batches of offcuts."""
    catalogue = seed * 1_000_000_007 + 9_876_543_211

    def pick(options):
        nonlocal catalogue
        catalogue, index = divmod(catalogue, options)
        return index

    long_yield = 2 + pick(4)
    short_yield = 1 + pick(2)
    kerf = 2 + pick(3)
    tail = 8 + pick(18)
    state = (10 + pick(20), 5 + pick(16), 0, 0)
    batches = (
        (30 + pick(7), 4 + pick(5)),
        (12 + pick(7), 18 + pick(5)),
        (20 + pick(7), 10 + pick(5)),
        (4 + pick(7), 28 + pick(5)),
    )
    schedule = tuple(
        (
            (0, 0, 0, 0, new_long),
            (1, 0, 0, 0, new_short),
            (long_yield, short_yield, 1, 0, 0),
            (long_yield * kerf, short_yield * kerf + tail, 0, 1, 0),
        )
        for new_long, new_short in batches
    )
    return state, schedule, ticks


def direct(state, schedule, ticks):
    """Run the saw for one shift per tick, then accept that shift's delivery."""
    longs, shorts, spacers, waste = state
    from_long, from_short = schedule[0][2][:2]
    long_loss, short_loss = schedule[0][3][:2]
    period = len(schedule)
    phase = 0
    for _ in range(ticks):
        shift = schedule[phase]
        spacers += longs * from_long + shorts * from_short
        waste += longs * long_loss + shorts * short_loss
        # The short remainder of each long offcut waits until the next shift.
        longs, shorts = shift[0][-1], longs + shift[1][-1]
        phase += 1
        if phase == period:
            phase = 0
    return longs, shorts, spacers, waste
