"""Batch calculations for the rink's four fixed reservation operations."""

from itertools import accumulate


def _sessions(state, schedule, ticks):
    if not ticks:
        return state
    lead = len(state) - 2
    period = len(schedule)
    cycles, rest = divmod(ticks, period)

    # Every reservation or walk-in is either admitted or still waiting.
    demand = sum(state[:-2])
    capacity = 0
    for i, step in enumerate(schedule):
        count = cycles + (i < rest)
        walkins = step[-2][-1]
        new = step[0][-1] + walkins
        if lead >= 2:
            new += step[1][-1]
        if lead == 3:
            new += step[2][-1]
        demand += count * new
        capacity += count * (walkins + step[-1][-1])

    # Reconstruct just the last one to three diagonals of booking additions.
    # Before the first shift the opening queues supply any missing entries.
    last = schedule[rest-1]
    first = last[0][-1]
    if lead == 1:
        waiting = (first,)
    else:
        second = last[1][-1]
        if ticks == 1:
            first += state[1]
            if lead == 3:
                second += state[2]
        else:
            prior = schedule[(rest-2) % period]
            first += prior[1][-1]
            if lead == 3:
                second += prior[2][-1]
                first += state[2] if ticks == 2 else schedule[(rest-3) % period][2][-1]
        waiting = (first, second) if lead == 2 else (first, second, last[2][-1])
    admitted = demand - sum(waiting)
    return waiting + (state[-2] + admitted, state[-1] + capacity - admitted)


def _changes(nxt, costs, queries):
    # The first link back to zero closes the regular rotation.
    length = nxt.index(0) + 1
    prefix = tuple(accumulate(costs[:length], initial=0))
    lap = prefix[-1]
    answers = []
    for position, steps in queries:
        charge = 0
        while steps and position >= length:
            charge += costs[position]
            position = nxt[position]
            steps -= 1
        if steps:
            wraps, end = divmod(position + steps, length)
            charge += wraps * lap + prefix[end] - prefix[position]
            position = end
        answers.append((position, charge))
    return tuple(answers)


def solve(jobs):
    results = []
    for kind, _, data in jobs:
        if kind == "sum":
            tariffs = data["tariffs"]
            value = 0
            for code, people, rentals, discounts in data["bookings"]:
                _, admission, rental, credit = tariffs[code-1]
                value += people*admission + rentals*rental - discounts*credit
        elif kind == "ranges":
            # Each duration k admits n-k+1 starts and k coached prefixes.
            n = data["n"]
            rate = 2*(n+1)*data["ice"] + (n+3)*data["coach"]
            value = n*(n+1)*(n+2)*rate // 24
        elif kind == "step":
            value = _sessions(*data)
        elif kind == "walk":
            value = _changes(*data)
        else:
            raise ValueError("unknown job kind")
        results.append(value)
    return tuple(results)
