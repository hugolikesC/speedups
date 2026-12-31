"""Eight small schedules where affine offsets make order observable."""


def cases():
    # Two reflections have identical linear parts but distinct centers.
    yield "mirror", (4,), (((-1, 7),), ((-1, -3),)), 2

    # A negative multiplier, seven set bits in the period count and a tail.
    yield "growth", (-2,), (((2, 3),), ((-3, 5),)), 255

    # The second step feeds the first step's vertical shift into x.
    yield "shear", (-4, 7), (
        ((1, 0, 3), (0, 1, -2)),
        ((1, -1, 5), (0, 1, 1)),
    ), 128

    # Two steps remain after the last complete three-step period.
    yield "braid", (-3, 2), (
        ((1, 2, 3), (-1, 1, -4)),
        ((2, -1, 5), (1, 1, -3)),
        ((-1, 2, -8), (1, -3, 6)),
    ), 47

    # Only the reset and later offsets survive a complete period.
    yield "reset", (3, -6, 9), (
        ((0, 1, 0, -5), (0, 0, 1, 3), (-1, 0, 0, 2)),
        ((0, 0, 0, 10), (0, 0, 0, -4), (0, 0, 0, 7)),
        ((1, 0, 2, -3), (-1, 1, 0, 6), (0, -1, 1, -1)),
    ), 100

    # The third step exactly undoes the first two in the specified order.
    yield "undo", (11, -9), (
        ((1, 1, 2), (0, 1, -3)),
        ((1, 0, -4), (-1, 1, 1)),
        ((0, -1, -4), (1, 1, 6)),
    ), 189

    # The same shift at each tick makes only the order of injections matter.
    yield "relay", (0, 0, 0, 0), tuple(
        ((0, 0, 0, 0, incoming), (1, 0, 0, 0, 0),
         (0, 1, 0, 0, 0), (0, 0, 1, 0, 0))
        for incoming in (5, -9, 12)
    ), 239

    # Almost cancelling large biases leave a signed unit in each field.
    yield "cancel", (1, -2), (
        ((1, 1, 499999), (-1, 1, -500000)),
        ((1, -1, -999998), (1, 1, 0)),
    ), 198
