"""Daily inventory flows at a warehouse with overnight receiving and staging."""

from random import Random


def _day(arriving, picked):
    # State order is dock, shelf, staged, receipts, dispatches, carton-nights.
    return (
        (0, 0, 0, 0, 0, 0, arriving),
        (1, 1, 0, 0, 0, 0, -picked),
        (0, 0, 0, 0, 0, 0, picked),
        (0, 0, 0, 1, 0, 0, arriving),
        (0, 0, 1, 0, 1, 0, 0),
        (1, 1, 0, 0, 0, 1, arriving),
    )


def generate(seed, ticks):
    """Start just before Monday's operations with Sunday's loads still on site."""
    rng = Random(seed)
    volume = 20 + rng.getrandbits(6)
    reserve = 2 * volume + rng.getrandbits(5)
    orders = tuple(volume * demand + rng.getrandbits(4) for demand in (3, 3, 2, 4, 4, 2, 1))
    mon, tue, wed, thu, fri, sat, sun = orders
    # Each delivery covers picks starting the next day, up to the next delivery.
    deliveries = (0, wed + thu, 0, fri + sat + sun, 0, 0, mon + tue)
    state = (mon + tue, reserve, sun, 0, 0, 0)
    schedule = tuple(_day(arriving, picked) for arriving, picked in zip(deliveries, orders))
    return state, schedule, ticks


def direct(state, schedule, ticks):
    """Replay every day using the warehouse's two scheduled quantities."""
    if not ticks:
        return state
    dock, shelf, staged, receipts, dispatches, nights = state
    plan = tuple((step[0][-1], step[2][-1]) for step in schedule)
    weeks, days = divmod(ticks, len(plan))
    for week in range(weeks + 1):
        for arriving, picked in (plan if week < weeks else plan[:days]):
            dispatches += staged
            shelf += dock - picked
            dock = arriving
            staged = picked
            receipts += arriving
            nights += dock + shelf + staged
    return dock, shelf, staged, receipts, dispatches, nights
