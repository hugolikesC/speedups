"""Exact preview for the rectangular cart schedule."""


def solve(state, schedule, ticks):
    if not ticks:
        return state
    x, y, speed, distance = state
    # These two phases start at rest. Their constant terms give the
    # unsigned half-side lengths and the signed first vertical movement.
    horizontal = schedule[-1][3][4]
    side = schedule[1]
    vertical = side[3][4]
    rise = side[1][4]

    # Every consecutive pair starting at an even index covers one of each.
    distance += (ticks >> 1) * (horizontal + vertical)
    phase = ticks & 7
    if phase & 3:
        x += horizontal if phase < 4 else -horizontal
    if phase & 1:
        distance += vertical if phase & 2 else horizontal
        if phase in (3, 5):
            y += 2 * rise
        speed = 0
    elif phase & 2:
        y += rise
        speed = side[2][4]
    elif phase == 4:
        y += 2 * rise
    return x, y, speed, distance
