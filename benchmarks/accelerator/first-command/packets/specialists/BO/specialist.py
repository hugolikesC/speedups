"""One-batch estimates for hardware, edge tape, production and trolley trips."""

from itertools import accumulate


def _production(data):
    initial, schedule, ticks = data
    if not ticks:
        return initial
    stations = len(initial) - 1
    period = len(schedule)

    # With just the compulsory advance phase, every waiting field is a
    # delayed copy of the same inflow or an untouched initial batch.
    if period == 1:
        shift = schedule[0]
        intake = shift[0][-1]
        moved = min(stations, ticks)
        waiting = (intake,) * moved + initial[:stations - moved]
        total = sum(initial) + ticks * (intake + shift[-1][-1])
        return waiting + (total - sum(waiting),)

    # Transfers and holds preserve the sum across all stations and stock.
    cycles, remainder = divmod(ticks, period)
    total = sum(initial)
    for phase, shift in enumerate(schedule):
        total += (cycles + (phase < remainder)) * (shift[0][-1] + shift[-1][-1])

    # Work backwards. Each live station maps to the waiting field where
    # its kits finish. Stations already guaranteed to finish form a suffix.
    route = list(range(stations))
    waiting = [0] * stations
    while ticks and route:
        ticks -= 1
        phase = ticks % period
        shift = schedule[phase]
        waiting[route[0]] += shift[0][-1]
        if phase == 0:
            # A simultaneous advance takes the destinations one place left.
            route.pop(0)
        else:
            last = len(route) - 1
            for i in range(last):
                if shift[i + 1][i]:
                    route[i] = route[i + 1]
            if shift[last + 1][last]:
                route.pop()
    for i, target in enumerate(route):
        waiting[target] += initial[i]
    return (*waiting, total - sum(waiting))


def _trolley(data):
    nxt, costs, queries = data
    # The shop requests one complete lap from its bench before any trips.
    length = queries[0][1]
    if len(queries) == 1:
        return ((0, sum(costs[:length])),)
    prefix = tuple(accumulate(costs[:length], initial=0))
    lap = prefix[-1]
    trips = [(0, lap)]
    for stop, ticks in queries[1:]:
        seconds = 0
        while stop >= length and ticks:
            seconds += costs[stop]
            stop = nxt[stop]
            ticks -= 1
        if ticks:
            turns, end = divmod(stop + ticks, length)
            seconds += turns * lap + prefix[end] - prefix[stop]
            stop = end
        trips.append((stop, seconds))
    return tuple(trips)


def solve(jobs):
    """Compute each workshop job independently in the requested order."""
    results = []
    for kind, _, data in jobs:
        if kind == "sum":
            quantities = [0] * 5
            for model, units, _, _ in data["orders"]:
                quantities[model] += units
            cents = 0
            for model, pieces, price, _ in data["fittings"]:
                cents += quantities[model] * pieces * price
            results.append(cents)
        elif kind == "ranges":
            n = data["n"]
            base = data["span"] + 2 * data["depth"]
            slope = data["gain"] - data["taper"]
            results.append(data["copies"] * n * (n + 1) * (3 * base + 2 * (n - 1) * slope) // 6)
        elif kind == "step":
            results.append(_production(data))
        elif kind == "walk":
            results.append(_trolley(data))
        else:
            raise ValueError("Unrecognized workshop job")
    return tuple(results)
