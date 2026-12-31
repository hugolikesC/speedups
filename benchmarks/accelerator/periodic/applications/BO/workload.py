"""Sample a planar arm in millimetres at each stop of a calibration cycle."""


def _step(ex, ey, x, y):
    """Expand four pose rows to sample the new tip in the same update."""
    motion = tuple(row[:4] + (0, 0, row[4]) for row in (ex, ey, x, y))
    return motion + (x[:4] + (1, 0, x[4]), y[:4] + (0, 1, y[4]))


def generate(seed, ticks):
    """Decode a fixture and a straight starting pose from an integer seed."""
    dx, dy = ((1, 0), (0, 1), (-1, 0), (0, -1))[seed & 3]
    upper = 200 + ((seed >> 2) & 127)
    reach = upper + 100 + ((seed >> 9) & 127)
    # Mount the shoulder with clearance for the tip on the left and
    # clearance for the elbow below the top rail.
    ax = reach + ((seed >> 16) & 255)
    ay = -upper - ((seed >> 24) & 255)
    state = (ax + upper * dx, ay + upper * dy,
             ax + reach * dx, ay + reach * dy, 0, 0)

    # A counterclockwise shoulder turn moves both endpoints about (ax, ay).
    s, d = ax + ay, ay - ax
    swing = _step((0, -1, 0, 0, s), (1, 0, 0, 0, d),
                  (0, 0, 0, -1, s), (0, 0, 1, 0, d))
    # Elbow turns fix the elbow and rotate just the tip about it.
    hold_x, hold_y = (1, 0, 0, 0, 0), (0, 1, 0, 0, 0)
    bend = _step(hold_x, hold_y, (1, -1, 0, 1, 0), (1, 1, -1, 0, 0))
    extend = _step(hold_x, hold_y, (1, 1, 0, -1, 0), (-1, 1, 1, 0, 0))
    return state, (swing, bend, swing, extend), ticks


def direct(state, schedule, ticks):
    """Execute each commanded motion and sample, including any partial cycle."""
    ex, ey, x, y, total_x, total_y = state
    s = schedule[0][0][-1]
    d = schedule[0][1][-1]
    cycles, tail = divmod(ticks, 4)
    for _ in range(cycles):
        ex, ey, x, y = s - ey, d + ex, s - y, d + x
        total_x += x
        total_y += y

        x, y = ex + y - ey, ey + ex - x
        total_x += x
        total_y += y

        ex, ey, x, y = s - ey, d + ex, s - y, d + x
        total_x += x
        total_y += y

        x, y = ex + ey - y, ey + x - ex
        total_x += x
        total_y += y

    if tail:
        ex, ey, x, y = s - ey, d + ex, s - y, d + x
        total_x += x
        total_y += y
    if tail >= 2:
        x, y = ex + y - ey, ey + ex - x
        total_x += x
        total_y += y
    if tail == 3:
        ex, ey, x, y = s - ey, d + ex, s - y, d + x
        total_x += x
        total_y += y
    return ex, ey, x, y, total_x, total_y
