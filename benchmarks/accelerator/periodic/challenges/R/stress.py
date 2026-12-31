"""Affine schedules that expose incorrect offset propagation across squares."""


def cases():
    yield (
        "turn", (5, -2),
        (((0, 1, 3), (-1, 0, -7)),),
        2,
    )
    yield (
        "shear", (7, -4),
        (((1, 2, -3), (0, 1, 5)),),
        4,
    )
    yield (
        "delay", (12, -3, 8),
        (((0, 0, 0, 9), (1, 0, 0, -5), (0, 1, 0, 2)),),
        8,
    )
    yield (
        "cascade", (-8, 3, 11),
        (((-1, 1, 0, 7), (0, -1, 1, -4), (0, 0, -1, 2)),),
        16,
    )
    # Identical linear parts make a reversed period differ only in its offset.
    yield (
        "twins", (2, -1),
        (((1, 1, 2), (0, 1, -3)),
         ((1, 1, -5), (0, 1, 7))),
        64,
    )
    yield (
        "mixed", (8, -5, 1),
        (((1, 0, 1, 1), (0, 1, 0, -3), (0, 0, 1, 4)),
         ((1, -1, 0, -2), (0, 1, 1, 8), (0, 0, 1, -1)),
         ((1, 0, 0, 5), (0, -1, 0, -9), (0, 0, 1, 2))),
        99,
    )
    # In both partial periods the trailing updates compose to a translation.
    yield (
        "prefix", (6, -2),
        (((1, 0, -2), (0, 1, 9)),
         ((1, 3, 4), (0, 1, 1))),
        129,
    )
    yield (
        "suffix", (-1, 5, -6),
        (((1, 2, 0, 1), (0, 1, 0, -4), (0, 0, 1, 3)),
         ((1, -2, 0, -6), (0, 1, 0, 2), (0, 0, 1, -8)),
         ((1, 0, 0, 3), (0, 1, 0, 5), (0, 0, 1, -7)),
         ((2, 0, 0, 7), (1, 1, 0, -3), (0, -2, 1, 2))),
        255,
    )
