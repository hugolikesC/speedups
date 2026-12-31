"""Compare the number of delivery totes moving with the dispatch plan."""

from collections import Counter
from itertools import accumulate


def generate(seed, n, horizon):
    if not (0 <= n <= 200_000 and 0 <= horizon <= 10**15):
        raise ValueError("invalid route dimensions")
    state = (seed * 7_919 + 541) & 0xffffffff

    def pick(limit):
        nonlocal state
        state = (1_664_525 * state + 1_013_904_223) & 0xffffffff
        return (state * limit) >> 32

    # The first tick whose centre reaches a boundary at the given second.
    def tick(second):
        return (second * horizon + 43_199) // 86_400

    events = []
    remaining = n // 2
    while remaining:
        stops = min(remaining, 4 + pick(10))
        drops = [1 + pick(9) for _ in range(stops)]
        cargo = sum(drops)
        # Departures are booked in five-minute slots in three dispatch waves.
        planned = ((360, 600, 840)[pick(3)] + 5 * pick(6)) * 60
        actual = planned + 30 * (pick(25) - 6)
        base_minutes = 5 + pick(9)
        delayed_leg = pick(2 * stops)
        for leg, delivered in enumerate(drops):
            travel = (base_minutes + pick(6)) * 60
            handling = (2 + delivered // 2 + pick(3)) * 60
            observed = travel + 15 * (pick(21) - 8)
            if leg == delayed_leg:
                observed += 60 * (3 + pick(6))

            # A vehicle at a stop contributes nothing to moving cargo.
            events.append((tick(planned), tick(planned + travel), -cargo))
            events.append((tick(actual), tick(actual + observed), cargo))
            planned += travel + handling
            actual += observed + handling + 30 * (pick(7) - 2)
            cargo -= delivered
        remaining -= stops

    # An odd record is one unscheduled point-to-point delivery.
    if n % 2:
        start = (540 + pick(480)) * 60
        stop = start + (15 + pick(46)) * 60
        events.append((tick(start), tick(stop), 1 + pick(16)))
    return horizon, tuple(events)


def direct(horizon, events):
    """Build the full difference array only for small reporting windows."""
    if not horizon:
        return ()
    changes = [0] * (horizon + 1)
    for start, stop, amount in events:
        changes[start] += amount
        changes[stop] -= amount
    changes.pop()
    return tuple(sorted(Counter(accumulate(changes)).items()))
