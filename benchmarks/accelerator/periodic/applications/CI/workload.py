"""Daily capacity plan for a cabinet door repair workshop."""

from itertools import cycle


def _day(arrivals, bonded, finished):
    change = arrivals - bonded
    return (
        (1, 0, 0, 0, 0, 0, change),
        (0, 0, 0, 0, 0, 0, bonded),
        (0, 1, 1, 0, 0, 0, -finished),
        (0, 0, 0, 1, 0, 0, finished),
        (1, 0, 0, 0, 1, 0, change),
        (0, 1, 1, 0, 0, 1, -finished),
    )


def generate(seed, ticks):
    """Choose a five-day work plan independently of the requested horizon."""
    # Separate bit fields select small variations in demand and staffing.
    extra = seed & 3
    lost = (seed >> 2) & 3
    transfer = (seed >> 4) & 3
    base = 12 + ((seed >> 6) & 7)
    waiting = 4 + ((seed >> 9) & 7)
    ready = 4 + ((seed >> 12) & 7)

    # Monday opens with the previous Friday's bonded batch still curing.
    state = (waiting, base - 2, ready, 0, 0, 0)
    schedule = (
        _day(base + 4 + extra, base - 3, base - 3),
        _day(base - 1, base + 3 + transfer, base + 1),
        _day(base + 1, base + 2 - transfer, base),
        _day(base - 4, base, base + 4),
        _day(base, base - 2, base - 2 - lost),
    )
    return state, schedule, ticks


def direct(state, schedule, ticks):
    """Apply one shift at a time and accumulate the two closing queues."""
    if not ticks:
        return state
    waiting, curing, ready, completed, waiting_days, ready_days = state
    plan = ((day[0][-1], day[1][-1], day[3][-1]) for day in schedule)
    for _, (change, bonded, finished) in zip(range(ticks), cycle(plan)):
        waiting += change
        ready += curing - finished
        curing = bonded
        completed += finished
        waiting_days += waiting
        ready_days += ready
    return waiting, curing, ready, completed, waiting_days, ready_days
