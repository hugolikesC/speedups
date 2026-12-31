"""Plan the next row of a stepped mosaic strip and track gantry travel."""

from itertools import cycle


def generate(seed, ticks):
    # Tile centre pitches in millimetres, including the joint allowance.
    catalogue = ((50, 50), (100, 50), (150, 100), (200, 100),
                 (80, 80), (120, 60), (200, 200), (300, 150))
    variant, size = divmod(seed, len(catalogue))
    pitch, rise = catalogue[size]
    half = pitch // 2
    flank = 2 + ((variant + size) & 3)
    tiles = 10 + ((variant >> 2) & 63)
    radius = (tiles - 1) * half
    state = (-radius, radius, rise // 2, 0)

    # On the narrowing flank both margins advance inward by half a tile.
    # The head reverses direction at each row, including the widest one.
    schedule = []
    direction = 1
    for change in (-half, half):
        for _ in range(flank):
            jog = direction * change
            schedule.append((
                (0, 1, 0, 0, jog),
                (1, 0, 0, 0, -jog),
                (0, 0, 1, 0, rise),
                (-direction, direction, 0, 1, rise + half),
            ))
            direction = -direction
    return state, tuple(schedule), ticks


def direct(state, schedule, ticks):
    if not ticks:
        return state
    first, last, y, travel = state
    rise = schedule[0][2][-1]
    transfer = schedule[0][3][-1]
    moves = cycle((step[0][-1], step[3][1]) for step in schedule)
    for _ in range(ticks):
        jog, direction = next(moves)
        travel += direction * (last - first) + transfer
        first, last = last + jog, first - jog
        y += rise
    return first, last, y, travel
