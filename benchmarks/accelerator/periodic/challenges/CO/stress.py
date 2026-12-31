"""Single-step schedules on either side of binary jump boundaries."""


def cases():
    """Yield eight exact inputs for a simultaneous affine update."""
    yield "idle", (-999999,), (((0, 1000000),),), 0

    # The sum of the three coordinates is invariant under this dense step.
    dense = ((2, 1, 1, 3), (-2, -1, -2, -5), (1, 1, 2, 2))
    yield "single", (-5, 9, 3), (dense,), 1

    # Store the chain out of order. Measured relative to one, each stage
    # multiplies its predecessor's previous reading by -999999.
    path = (2, 7, 0, 11, 4, 14, 8, 1, 13, 5, 15, 9, 3, 12, 6, 10)
    initial = (-6, 11, 1, 13, -17, 23, 8, -2, 9, 14, -5, 4, -10, 15, 7, -18)
    rows = [[0] * 17 for _ in path]
    rows[path[0]][path[0]] = 1
    rows[path[0]][-1] = 3
    for source, destination in zip(path, path[1:]):
        rows[destination][source] = -999999
        rows[destination][-1] = 1000000
    delay = (tuple(tuple(row) for row in rows),)
    yield "lagbefore", initial, delay, 15
    yield "lagat", initial, delay, 16
    yield "lagafter", initial, delay, 17

    # The middle coordinate flips between -4 and 6. The two other
    # coordinates accumulate different changes on the two phases.
    flip = (((-1, 3, 0, 5), (0, -1, 0, 2), (1, -1, 1, 7)),)
    start = (13, -4, 6)
    yield "oddbefore", start, flip, 127
    yield "even", start, flip, 128
    yield "oddafter", start, flip, 129
