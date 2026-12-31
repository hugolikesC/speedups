"""Two local updates that later exchange values in the same step."""


def cases():
    drift = ((1, 0, 3), (0, 1, -2))
    swap = ((0, 1, 1), (1, 0, -5))
    yield "swap", (-4, 9), (drift, swap), 2

    shift = ((1, 0, 1), (0, 1, -2))
    blend = ((2, 1, 3), (-3, -2, -1))
    yield "mix", (5, -6), (shift, blend), 255

    # Each ledger posts its own rate before the two revised rates swap.
    accrue = ((1, 0, 0, 0, 1), (1, 1, 0, 0, 0),
              (0, 0, 1, 0, -2), (0, 0, 1, 1, 0))
    trade = ((0, 0, 1, 0, 0), (0, 1, 0, 0, 0),
             (1, 0, 0, 0, 0), (0, 0, 0, 1, 0))
    yield "banks", (3, -4, -1, 9), (accrue, trade), 40

    # The components initially occupy even and odd positions.
    local = ((0, 0, 1, 0, 1), (0, 0, 0, 1, -1),
             (1, 0, 0, 0, 0), (0, 1, 0, 0, 2))
    cross = ((0, 1, 0, 0, 0), (-1, 0, 0, 0, 0),
             (0, 0, 0, 1, 0), (0, 0, 1, 0, 0))
    move = ((1, 0, 0, 0, -2), (0, 1, 0, 0, 3),
            (0, 0, 1, 0, 4), (0, 0, 0, 1, -5))
    yield "braid", (1, -5, 4, 7), (local, cross, move), 5

    prepare = ((1, 0, 0, 0), (1, 1, 0, 0), (0, 0, 1, 4))
    combine = ((0, 0, 1, 0), (0, 1, 1, 0), (1, -1, 0, 0))
    reset = ((0, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 7))
    yield "clearing", (2, 3, -4), (prepare, combine, reset), 20

    # The inverse hides both cross-dependencies from the full period map.
    m = 1_000_000
    push = ((1, 0, 500000), (0, 1, -300000))
    couple = ((m, 1, 0), (m - 1, 1, 0))
    undo = ((1, -1, 0), (1 - m, m, 0))
    yield "hidden", (8, -3), (push, couple, undo), 191

    # Only the sixteenth step crosses between the two components.
    local_steps = tuple(((1, 0, i), (0, 1, -2 * i)) for i in range(1, 16))
    exchange = ((0, 1, -7), (1, 0, 3))
    yield "late", (-3, 8), local_steps + (exchange,), 255

    # Rotate within each bank of eight. Swapping the two leaders then
    # joins the two rings into a single rotation of all sixteen slots.
    state = (m, 9, -4, 17, 0, -2, 1, 6, -m, 33, 5, 8, -11, -1, 12, 2)
    rotate = tuple(tuple(int(j == source) for j in range(16)) + (0,)
                   for source in (7, 0, 1, 2, 3, 4, 5, 6, 15, 8, 9, 10, 11, 12, 13, 14))
    bridge = tuple(tuple(int(j == source) for j in range(16)) + (0,)
                   for source in (8, 1, 2, 3, 4, 5, 6, 7, 0, 9, 10, 11, 12, 13, 14, 15))
    yield "rings", state, (rotate, bridge), 253
