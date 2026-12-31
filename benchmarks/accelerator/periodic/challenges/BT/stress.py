"""Adjacent horizons at the first schedule boundary."""


def cases():
    state = (-7, 4, 10)
    single = (((0, 1, 0, 3), (-1, 0, 1, -5), (0, 0, 0, -2)),)
    yield "empty", state, single, 0
    yield "once", state, single, 1

    state = (8, -5, 4)
    transfer = (
        ((1, 0, 0, 3), (0, 1, 0, 0), (0, 0, 1, -2)),
        ((1, 0, -1, 0), (0, 1, 2, 0), (0, 0, 1, 0)),
        ((0, 0, 0, -4), (1, 1, 0, 0), (1, 0, 0, 0)),
    )
    yield "staged", state, transfer, 2
    yield "flushed", state, transfer, 3
    yield "resumed", state, transfer, 4

    state = (3, -2)
    # Each outward step changes just one coordinate using the other.
    outward = (
        ((1, 1000000, 1), (0, 1, 0)),
        ((1, 0, 0), (-730001, 1, 8)),
        ((1, -890103, -11), (0, 1, 0)),
        ((1, 0, 0), (651029, 1, -2)),
        ((1, 401007, 13), (0, 1, 0)),
        ((1, 0, 0), (-999983, 1, -7)),
        ((1, -512033, 19), (0, 1, 0)),
        ((1, 0, 0), (874103, 1, 3)),
    )
    undo = tuple(((1, -h, -a), (-v, 1, -b))
                 for (_, h, a), (v, _, b) in reversed(outward[1:]))
    # Undo the first step and translate by (5, -3) simultaneously.
    final = ((1, -1000000, 4), (0, 1, -3))
    schedule = outward + undo + (final,)
    yield "sheared", state, schedule, 15
    yield "unwound", state, schedule, 16
    yield "again", state, schedule, 17
