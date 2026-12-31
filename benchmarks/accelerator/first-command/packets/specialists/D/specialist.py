"""Exact batch calculations for the four ferry planning tasks."""

from itertools import accumulate


def _wait(data):
    # Sailing numbers form an arithmetic progression. A singleton has
    # only offset zero, so a stride of one gives the same index.
    trips = data["sailings"]
    base = trips[0][0]
    stride = trips[1][0] - base if len(trips) > 1 else 1
    total = 0
    for trip, adults, children, lead in data["bookings"]:
        _, opening, delay, walk = trips[(trip - base) // stride]
        total += (adults + children) * (lead - opening + delay - walk)
    return total


def _rides(data):
    n, first = data["n"], data["first"]
    minutes, change = data["minutes"], data["change"]
    # Leg j carries (j+1)*(2*first+j)/2 people. Sum its cubic charge.
    return n * (n + 1) * (
        4 * minutes * (3 * first + n - 1)
        + change * (n - 1) * (8 * first + 3 * n - 2)
    ) // 24


def _boarding(data):
    state, schedule, ticks = data
    if not ticks:
        return state
    intake = [matrix[0][-1] for matrix in schedule]
    period = len(intake)
    cycles, extra = divmod(ticks, period)
    flow = cycles * sum(intake) + sum(intake[:extra])
    minutes = state[-1]
    final = []
    for i in range(len(state) - 2):
        # Every cohort shifts one station per tick, including on exit.
        if ticks > i:
            remaining = intake[(ticks - 1 - i) % period]
        else:
            remaining = state[i - ticks]
        final.append(remaining)
        # Departures here are arrivals at the next station. Each departure
        # contributes one passenger-minute at this station.
        flow += state[i] - remaining
        minutes += flow
    return (*final, state[-2] + flow, minutes)


def _connections(data):
    nxt, cost, queries = data
    # The first edge to zero closes the consecutively numbered loop.
    length = nxt.index(0) + 1
    prefix = list(accumulate(cost[:length], initial=0))
    lap = prefix[-1]
    answers = []
    for stop, hops in queries:
        elapsed = 0
        while stop >= length and hops:
            elapsed += cost[stop]
            stop = nxt[stop]
            hops -= 1
        if hops:
            laps, end = divmod(stop + hops, length)
            elapsed += laps * lap + prefix[end] - prefix[stop]
            stop = end
        answers.append((stop, elapsed))
    return tuple(answers)


def solve(jobs):
    """Return ordered answers for the fixed ferry formulas and data layouts."""
    answers = []
    for kind, _, data in jobs:
        if kind == "sum":
            result = _wait(data)
        elif kind == "ranges":
            result = _rides(data)
        elif kind == "step":
            result = _boarding(data)
        elif kind == "walk":
            result = _connections(data)
        else:
            raise ValueError("unknown job kind")
        answers.append(result)
    return tuple(answers)
