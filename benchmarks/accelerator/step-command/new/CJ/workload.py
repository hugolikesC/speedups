"""Duty and occupancy at a community hall with rotating volunteer teams."""

from itertools import cycle, islice


def generate(seed, ticks):
    """Decode an integer booking code into a five-block programme."""
    code, demand = divmod(seed, 11)
    code, extension = divmod(code, 4)
    code, guests = divmod(code, 8)
    code, rotation = divmod(code, 3)
    _, helpers = divmod(code, 3)
    teams = (2 + helpers, 3 + helpers, 4 + helpers)
    welcome, floor, relief = teams[rotation:] + teams[:rotation]
    attendance = (12 + guests, 28 + demand, 7 + guests, 24 + demand, 8 + guests)
    minutes = (20, 40 + 5 * extension, 15, 30 + 5 * extension, 15)

    # The previous duty pair spent fifteen minutes setting up without guests.
    setup = 15 * (floor + relief)
    state = (welcome, floor, relief, attendance[0], setup, setup)
    schedule = tuple(
        (
            (0, 0, 1, 0, 0, 0, 0),
            (1, 0, 0, 0, 0, 0, 0),
            (0, 1, 0, 0, 0, 0, 0),
            (0, 0, 0, 1, 0, 0, after - before),
            (span, span, 0, 0, 1, 0, 0),
            (span, span, 0, span, 0, 1, 0),
        )
        for span, before, after in zip(minutes, attendance, attendance[1:] + attendance[:1])
    )
    return state, schedule, ticks


def direct(state, schedule, ticks):
    welcome, floor, relief, visitors, duty, occupancy = state
    for step in islice(cycle(schedule), ticks):
        minutes = step[4][0]
        active = welcome + floor
        duty += active * minutes
        occupancy += (visitors + active) * minutes
        visitors += step[3][-1]
        welcome, floor, relief = relief, welcome, floor
    return welcome, floor, relief, visitors, duty, occupancy
