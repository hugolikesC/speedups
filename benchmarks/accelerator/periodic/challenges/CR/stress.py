"""Schedules whose fixed offsets coincide with values of live counters."""


def cases():
    # A live one and the implicit affine constant one have different futures.
    yield "one", (1,), (((1, 1),),), 255

    # Equal starting values and equal biases, opposite feedback signs.
    twins = ((1, 0, 0, -7), (0, -1, 0, -7), (1, -1, 1, 4))
    yield "twins", (-7, -7, 4), (twins,), 23

    # Reset to the initial x while the next row still needs the old x.
    drain = ((0, 0, 0, 8), (1, 0, 0, -3), (0, 1, 1, 5))
    add = ((1, 0, 0, 8), (0, 1, 0, -3), (0, 0, 1, 5))
    yield "drain", (8, -3, 5), (drain, add), 37

    # Each bias equals the other coordinate at entry.
    crossed = ((0, 1, -11), (1, 0, 6))
    yield "crossed", (6, -11), (crossed,), 129

    # The initially zero coordinate becomes an input to the running total.
    running = ((1, 1, 0, 0), (0, 1, 0, 5), (1, 0, 1, -2))
    yield "zero", (0, 5, -2), (running,), 63

    # Both bias vectors equal the state entering their first invocation.
    turn = ((0, 1, 0, 1), (0, 0, 1, -2), (1, 0, 0, 1))
    shift = ((1, 0, 0, -1), (0, 1, 0, -1), (0, 0, 1, 2))
    yield "phase", (1, -2, 1), (turn, shift), 251

    # The three identical linear adjustments cancel in a weighted sum.
    dense = ((3, 3, -5, 4), (2, 4, -5, -5), (2, 3, -4, 9))
    yield "dense", (4, -5, 9), (dense,), 97

    # Each step reflects one coordinate. The offset vector stays fixed.
    initial = (1000000, -1000000, 1, -1, 7, 7, -9, 2, 11, 4, -3, 8, 6, -5, 13, -2)
    steps = []
    for chosen in range(16):
        rows = []
        for i, bias in enumerate(initial):
            row = [0] * 16
            row[i] = -1 if i == chosen else 1
            rows.append(tuple(row) + (bias,))
        steps.append(tuple(rows))
    yield "reflect", initial, tuple(steps), 249
