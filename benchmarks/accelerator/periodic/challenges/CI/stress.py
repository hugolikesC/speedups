"""Repeated steps in long affine schedules, with and without shorter periods."""


def cases():
    drift = ((1, 0, 5), (0, 1, -3))
    yield "single", (-13, 7), (drift,) * 16, 255

    shear = ((1, 1, 2), (0, 1, -1))
    copies = tuple(tuple(tuple(list(row)) for row in shear) for _ in range(13))
    yield "clones", (7, -3), copies, 143

    shift = ((1, 0, 2), (0, 1, -3))
    swap = ((0, 1, 0), (1, 0, 0))
    yield "early", (-4, 11), (shift,) * 2 + (swap,) + (shift,) * 13, 211
    yield "late", (-4, 11), (shift,) * 15 + (swap,), 211
    yield "almost", (3, -5), (shift, swap) * 7 + (shift, shift), 159

    rotate = ((0, 1, 0, 1), (0, 0, 1, -1), (1, 0, 0, 3))
    reset = ((0, 0, 0, 4), (0, 0, 0, -2), (0, 0, 0, 9))
    yield "seam", (-17, 22, 8), (rotate,) * 5 + (reset,) + (rotate,) * 9, 185

    a = ((-1, 0, 4), (1, 1, 0))
    b = ((-1, 0, -5), (1, 1, 0))
    yield "bias", (-6, 9), (a, a, b, a, a, b, b, b, a, a, a, b, b, a), 11

    increment = ((1, 0, 0, 1), (0, 1, 0, 0), (0, 0, 1, 0))
    collect = ((1, 0, 0, 0), (1, 1, 0, 0), (0, 0, 1, 0))
    integrate = ((1, 0, 0, 0), (0, 1, 0, 0), (0, 1, 1, 0))
    yield "blocks", (-7, 3, -11), (increment, collect, increment, integrate) * 4, 251
