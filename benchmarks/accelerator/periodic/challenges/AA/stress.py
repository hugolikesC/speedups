"""Exact sign changes in affine updates and short schedules."""


def cases():
    yield "mirror", (-8,), (((-1, 13),),), 31

    yield "glide", (-23,), (((-1, 7),), ((-1, -12),)), 253

    skew = ((-1, 0, 0), (1, -1, 0))
    yield "skew", (-7, 5), (skew,), 254

    twist = ((0, 1, 0, 5), (0, 0, 1, -10), (-1, 0, 0, 9))
    yield "twist", (3, -5, 11), (twist,), 250

    mixed = tuple(
        ((-1, 0, 0, 0), (1, 1, 0, 0), (0, 1, 1, bias))
        for bias in (3, -5, 7, -5)
    )
    yield "mixed", (9, -4, -31), mixed, 242

    dense = ((-1, -4, 4, 5), (-2, -3, 4, -3), (-2, -4, 5, 7))
    yield "dense", (-2, 6, 11), (dense,), 197

    shift = (
        (0, -1, 0, 0, 0, 0),
        (0, 0, -1, 0, 0, 0),
        (0, 0, 0, -1, 0, 0),
        (0, 0, 0, 0, -1, 0),
    )
    late = tuple(shift + ((0, 0, 0, 0, -1, bias),) for bias in (10, -4, 3))
    yield "late", (-1, 7, -9, 2, 13), late, 124

    wide = ((-32768, 0, 0), (1, 1, 0))
    yield "wide", (524288, -7), (wide,), 255
