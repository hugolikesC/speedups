"""Exact read totals for a five-slot capture ring."""


def advance(state, schedule, ticks):
    if not ticks:
        return state
    a, b, c, d, e, replay, archive = state
    period = len(schedule)
    # Keep enough whole copies to address the five positions before phase 0
    # by negative indices, even when the recipe is shorter than the ring.
    phases = schedule if period >= 5 else schedule * (1 + 4 // period)

    if ticks < 5:
        # These windows are all expressed in the original coordinates.
        x = phases[0][0][7]
        rate = phases[0][5]
        replay += rate[0] * (a + b) + rate[2] * (c + d + e)
        if ticks == 1:
            return x, a, b, c, d, replay, archive + e
        y = phases[1][0][7]
        rate = phases[1][5]
        replay += rate[0] * (x + a) + rate[2] * (b + c + d)
        if ticks == 2:
            return y, x, a, b, c, replay, archive + e + d
        z = phases[2][0][7]
        rate = phases[2][5]
        replay += rate[0] * (y + x) + rate[2] * (a + b + c)
        if ticks == 3:
            return z, y, x, a, b, replay, archive + e + d + c
        rate = phases[3][5]
        replay += rate[0] * (z + y) + rate[2] * (x + a + b)
        return phases[3][0][7], z, y, x, a, replay, archive + e + d + c + b

    loads = [step[0][7] for step in phases]
    # Correct the fictitious prehistory in which the schedule ran forever.
    # Each original slot survives a different number of replay requests,
    # then contributes to exactly one archival read.
    a -= loads[-1]
    b -= loads[-2]
    c -= loads[-3]
    d -= loads[-4]
    e -= loads[-5]
    pair = a + b
    triple = c + d + e
    first = phases[0][5]
    second = phases[1][5]
    replay += ((first[0] + phases[3][5][2]) * pair
               + (second[0] + phases[4][5][2]) * a
               + first[2] * triple + second[2] * (b + c + d)
               + phases[2][5][2] * (pair + c))
    archive += pair + triple

    # Every visit to a given phase now sees the same five loads.
    cycles, tail = divmod(ticks, period)
    for i, step in enumerate(schedule):
        visits = cycles + (i < tail)
        rates = step[5]
        oldest = loads[i - 5]
        replay += visits * (rates[0] * (loads[i - 1] + loads[i - 2])
                            + rates[2] * (loads[i - 3] + loads[i - 4] + oldest))
        archive += visits * oldest
    return (loads[tail - 1], loads[tail - 2], loads[tail - 3],
            loads[tail - 4], loads[tail - 5], replay, archive)
