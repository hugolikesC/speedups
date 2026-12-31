"""Small affine schedules where reset, copy and scale must stay ordered."""


def cases():
    # A signed reset takes effect before the copy. Scaling includes an offset.
    yield "offset", (19, -7), (
        ((0, 0, -5), (0, 1, 0)),
        ((1, 0, 0), (1, 0, 0)),
        ((1, 0, 0), (0, -3, 2)),
    ), 3

    # A zero row clears an old value, including the bias from the last trip.
    yield "zero", (-1_000_000, 999_999), (
        ((0, 0, 0), (0, 1, 0)),
        ((1, 0, 0), (1, 0, 0)),
        ((1, 0, 2), (0, -1_000_000, -23)),
    ), 255

    # The three operations occupy different rows of the same step. Old
    # values pass down the pipeline for three ticks and affect its total.
    yield "pipeline", (3, -2, 5, 7), (
        ((0, 0, 0, 0, 11), (1, 0, 0, 0, 0),
         (0, -7, 0, 0, 0), (0, 0, 1, 1, 0)),
    ), 3

    # The source of three copies gets replaced during the copy step itself.
    yield "fanout", (41, -7, 9, -8), (
        ((0, 0, 0, 0, -4), (0, 1, 0, 0, 0),
         (0, 0, 1, 0, 0), (0, 0, 0, 1, 0)),
        ((0, 1, 0, 0, 0), (1, 0, 0, 0, 0),
         (1, 0, 0, 0, 0), (1, 0, 0, 0, 0)),
        ((2, 0, 0, 0, -1), (0, -3, 0, 0, 2),
         (0, 0, 5, 0, -7), (0, 0, 0, -1, 0)),
    ), 6

    # Stop after a reset. A separate signed rotation remains live.
    yield "ring", (17, -3, 9, -5), (
        ((0, 0, 0, 0, -6), (0, 1, 0, 0, 0),
         (0, 0, 1, 0, 0), (0, 0, 0, 1, 0)),
        ((1, 0, 0, 0, 0), (1, 0, 0, 0, 0),
         (0, 0, 0, 1, 0), (0, 0, 1, 0, 0)),
        ((4, 0, 0, 0, 0), (0, -5, 0, 0, 1),
         (0, 0, -1, 0, 0), (0, 0, 0, 1, 0)),
    ), 112

    # Stop after a cyclic copy, with the second scaling still pending.
    yield "copytail", (9, -1, -6), (
        ((0, 0, 0, -7), (0, 1, 0, 0), (0, 0, 1, 0)),
        ((0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 0)),
        ((-2, 0, 0, 1), (0, 3, 0, -5), (0, 0, -4, 2)),
    ), 5

    # The old destination feeds the accumulator while it receives the copy.
    yield "growth", (6, 7, -10), (
        ((0, 0, 0, 5), (0, 1, 0, 0), (0, 0, 1, 0)),
        ((1, 0, 0, 0), (1, 0, 0, 0), (0, 1, 1, 0)),
        ((-1, 0, 0, 0), (0, -3, 0, 1), (0, 0, 10_000, -4)),
    ), 189

    # Here the reset is the last step. Only the first copy sees the input.
    yield "wrap", (2, -9, 5), (
        ((1, 0, 0, 0), (1, 0, 0, 0), (0, 1, 1, 0)),
        ((-3, 0, 0, 0), (0, 2, 0, 0), (0, 0, 1, 0)),
        ((0, 0, 0, 5), (0, 1, 0, 0), (0, 0, 1, 0)),
    ), 17
