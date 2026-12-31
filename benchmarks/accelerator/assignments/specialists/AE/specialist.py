"""Advance the three-leg print trolley and both running counters."""


def advance(state, ticks):
    if ticks == 0:
        return tuple(state)
    a, b, c, u, v, w, transfers, seconds = state
    rounds, extra = divmod(ticks, 3)
    moved = rounds * (a + b + c)
    travel = rounds * (u + v + w)
    if extra == 1:
        moved += a
        travel += u
        a, b, c = b, c, a
        u, v, w = v, w, u
    elif extra == 2:
        moved += a + b
        travel += u + v
        a, b, c = c, a, b
        u, v, w = w, u, v
    transfers += moved
    seconds += travel + 10 * ticks + 8 * moved
    return a, b, c, u, v, w, transfers, seconds
