"""Short schedules that discard information at different phases."""


def cases():
    # The last partial period stops immediately before a complete reset.
    yield "overwrite", (9, -6), (
        ((1, 1, 1), (1, -2, -1)),
        ((0, 0, -7), (0, 0, 4)),
        ((0, 1, -3), (2, 1, 3)),
    ), 52

    # Proportional linear rows have different offsets. Stop at that step.
    yield "parallel", (-5, 8), (
        ((0, 1, 1), (-1, 0, 2)),
        ((1, 1, 3), (2, 2, -4)),
        ((-1, 1, 0), (0, 1, 1)),
    ), 113

    # One direction disappears, while the other grows beyond machine width.
    yield "bigint", (2, -3), (
        ((1, 2, 3), (1, -1, -2)),
        ((1, 0, -3), (2, 0, 1)),
    ), 254

    # Neither projection alone is a full reset. Together they erase the past.
    yield "pairloss", (-11, 7), (
        ((1, 1, 0), (1, 1, 3)),
        ((1, -1, 0), (0, 1, 2)),
        ((1, 0, -1), (-1, 0, 4)),
        ((1, 2, 0), (-1, 1, 1)),
    ), 126

    # Stop while the last surviving original value is still in the pipeline.
    yield "pipeline", (-8, 4, 13, -6), (
        ((0, 0, 0, 1, 0), (0, 0, 1, 0, 0), (0, 1, 0, 0, 0), (1, 0, 0, 0, 0)),
        ((0, 0, 0, 0, 7), (0, 0, 0, 1, -1), (0, 0, 1, 0, 2), (0, 1, 0, 0, -3)),
    ), 7

    # The old third field still contributes on the tick that clears it.
    yield "crossfeed", (2, -4, -7), (
        ((1, 0, 1, 1), (1, 1, 0, 0), (0, 0, 0, 0)),
        ((1, 0, 0, -1), (0, 1, 0, 2), (0, 0, 1, 3)),
    ), 255

    # Every linear coefficient in the middle step is nonzero.
    yield "dense", (-3, -2, 5), (
        ((0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 0)),
        ((1, 2, 1, 0), (1, 3, 2, 0), (2, 5, 3, 4)),
        ((-1, -1, 1, 0), (2, -1, 0, -1), (-1, 1, 0, 2)),
    ), 123

    # Two coordinates cycle immediately. The third has a transient.
    yield "turn", (8, -2, 17), (
        ((1, 0, 1, 0), (0, 1, -1, 0), (0, 0, 1, 0)),
        ((1, 0, -1, 0), (0, 1, 1, 0), (1, 1, 0, 5)),
        ((0, -1, 0, 1), (1, 0, 0, 2), (0, 0, 1, -1)),
        ((1, 0, 0, 3), (0, 1, 0, -1), (0, 0, 1, 2)),
    ), 209
