"""Advance the three-stop cart and its two cumulative meters."""


def advance(state, ticks):
    a, b, c, u, v, w, metres, seconds = state
    laps, remainder = divmod(ticks, 3)
    blocks = laps * (a + b + c)
    crates = laps * (u + v + w)

    # An incomplete circuit contributes its leading legs before rotation.
    if remainder == 1:
        blocks += a
        crates += u
        a, b, c = b, c, a
        u, v, w = v, w, u
    elif remainder == 2:
        blocks += a + b
        crates += u + v
        a, b, c = c, a, b
        u, v, w = w, u, v

    metres += 100 * blocks
    seconds += 20 * blocks + 15 * crates + 45 * ticks
    return a, b, c, u, v, w, metres, seconds
