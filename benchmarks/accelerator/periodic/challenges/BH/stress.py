"""Full schedules restore every input. Each requested prefix changes the state."""


def cases():
    reflection = ((-1, 7),)
    yield "reflect", (-9,), (reflection, reflection), 5

    yield "translate", (1_000_000,), (
        ((1, 1_000_000),),
        ((1, -1),),
        ((1, -999_999),),
    ), 254

    # A shear and a swap have a single affine inverse in this order.
    yield "swap", (-4, 6), (
        ((1, 2, 3), (0, 1, 0)),
        ((0, 1, 0), (1, 0, 0)),
        ((-2, 1, -3), (1, 0, 0)),
    ), 62

    # The first step fixes this input, yet the next two steps change it.
    yield "quiet", (3, -1), (
        ((1, 1, 1), (0, 1, 0)),
        ((1, 0, 0), (2, 1, 0)),
        ((0, -1, 0), (1, 0, 0)),
        ((1, 3, -1), (-1, -2, 0)),
    ), 127

    yield "mixed", (4, -6, 9), (
        ((1, 0, 0, 1), (0, 1, 0, -2), (0, 0, 1, 3)),
        ((0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 0)),
        ((-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, -1, 0)),
        ((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0)),
        ((-1, 0, 0, -1), (0, -1, 0, 2), (0, 0, 1, -3)),
    ), 68

    # The prefix exceeds 64 bits before the reverse shears undo it.
    m = 1_000_000
    yield "wide", (1, -23), (
        ((1, m, 0), (0, 1, 0)),
        ((1, 0, 0), (-m, 1, 0)),
        ((1, m, 0), (0, 1, 0)),
        ((1, -m, 0), (0, 1, 0)),
        ((1, 0, 0), (m, 1, 0)),
        ((1, -m, 0), (0, 1, 0)),
    ), 249

    carousel = (
        (0, 1, 0, 0, 1),
        (0, 0, 1, 0, -2),
        (0, 0, 0, 1, 4),
        (1, 0, 0, 0, -3),
    )
    yield "carousel", (7, -4, 10, 0), (carousel,) * 4, 130

    # Offsets follow the original first coordinate around a rotating register.
    steps = []
    offsets = (-8, -7, -6, -5, -4, -3, -2, -1, 1, 2, 3, 4, 5, 6, 7, 8)
    for slot, change in enumerate(offsets):
        rows = []
        for i in range(16):
            source = i + 1 if i < 15 else 0
            row = tuple(int(j == source) for j in range(16))
            rows.append(row + (change if i == 15 - slot else 0,))
        steps.append(tuple(rows))
    yield "moving", tuple(range(-8, 8)), tuple(steps), 255
