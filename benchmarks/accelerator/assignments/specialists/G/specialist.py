"""Exact random access to two independent cubic forward-difference chains."""


def advance(state, ticks):
    """Return the full camera state after ticks simultaneous updates."""
    x, dx, ax, jx, y, dy, ay, jy = state
    # Crossing two or three links requires that many distinct ordered frames.
    pairs = ticks * (ticks - 1) // 2
    triples = pairs * (ticks - 2) // 3
    return (
        x + ticks * dx + pairs * ax + triples * jx,
        dx + ticks * ax + pairs * jx,
        ax + ticks * jx,
        jx,
        y + ticks * dy + pairs * ay + triples * jy,
        dy + ticks * ay + pairs * jy,
        ay + ticks * jy,
        jy,
    )
