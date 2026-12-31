"""Short schedules that expose incorrect handling of the last partial period."""


def cases():
    # The very first prefix ends before a destructive reset.
    opening = (
        ((1, 1, 0), (0, 1, 2)),
        ((0, 1, 0), (-1, 0, 1)),
        ((0, 0, 9), (0, 0, -4)),
        ((1, 0, -3), (0, 1, 1)),
    )
    yield "opening", (4, -1), opening, 2

    # One extra reflection after seventy complete translations.
    reflect = (((-1, 3),), ((1, 5),), ((-1, -2),))
    yield "reflect", (-4,), reflect, 211

    # Stop on either side of the very same reset.
    reset = (
        ((1, 1, 0), (0, 1, 1)),
        ((0, -1, 0), (1, 0, 2)),
        ((0, 0, 5), (0, 0, -4)),
        ((2, 1, 0), (0, 1, 3)),
        ((1, 0, -1), (-1, 1, 0)),
    )
    yield "before", (7, -2), reset, 207
    yield "after", (7, -2), reset, 208

    # The last two steps undo the first two, but neither undo runs at the end.
    undo = (
        ((1, 2, 3), (0, 1, 0)),
        ((1, 0, 0), (-1, 1, 2)),
        ((1, 0, 0), (1, 1, -2)),
        ((1, -2, -3), (0, 1, 0)),
    )
    yield "undo", (7, -2), undo, 254

    # The final prefix permutes the accumulated coordinates.
    turn = (
        ((0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 0)),
        ((1, 1, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0)),
        ((0, 0, 1, 1), (1, 0, 0, 0), (0, 1, 0, 0)),
    )
    yield "turn", (2, -3, 4), turn, 197

    # Exactly 32 complete periods, then three of four scalar steps.
    stretch = (((1, 2),), ((-3, 1),), ((1, -5),), ((-2, -20),))
    yield "stretch", (-7,), stretch, 131

    # Fifteen steps into a 16-step period. The second field uses the old first.
    longtail = tuple(((-1, 0, -i if i % 2 else i), (1, 1, 0))
                     for i in range(1, 17))
    yield "longtail", (-7, 13), longtail, 255
