"""Alternating affine projections with different surviving information."""


def _copy(dimension, field):
    return tuple(int(i == field) for i in range(dimension)) + (0,)


def cases():
    # The first projection determines which opening coordinate survives.
    left = ((1, 0, 0), (1, 0, 7))
    right = ((0, 1, -2), (0, 1, 0))
    yield "forward", (5, -12), (left, right), 253
    yield "reverse", (5, -12), (right, left), 253

    # Two copies cancel when recombined, but both copies remain visible.
    split = ((1, 0, 0, 0), (1, 0, 0, 3), (-2, 0, 0, 8))
    merge = ((0, 2, 1, 0), (0, 1, 0, 0), (0, 0, 1, 0))
    yield "lastcopy", (-9, 4, 15), (split, merge), 2

    # Both projections mix every input. The second erases the first
    # projection's entire linear image while preserving an affine offset.
    blend = ((1, 1, -1, 1), (1, 1, -1, 2), (1, 1, -1, 3))
    erase = ((2, -1, -1, 2), (4, -2, -2, 1), (-2, 1, 1, 3))
    yield "dense", (-6, 9, 22), (blend, erase), 239

    reflect = ((1, 0, 0), (-1, 0, 3))
    replace = ((0, 1, -4), (0, 1, 0))
    yield "reflect", (9, -2), (reflect, replace), 248

    # A complete cycle updates the first pair by (x+y, y+1). The
    # unfinished cycle writes only the second pair.
    stage = ((1, 0, 0, 0, 0), (0, 1, 0, 0, 0),
             (1, 1, 0, 0, 0), (0, 1, 0, 0, 1))
    publish = tuple(_copy(4, i) for i in (2, 3, 2, 3))
    yield "curve", (5, -3, 97, -42), (stage, publish), 121

    # The last surviving original field expires one tick later in the
    # backup bank than in the primary bank.
    copy = tuple(_copy(16, i) for i in range(8)) * 2
    move = ((0,) * 16 + (-5,),) + tuple(_copy(16, i) for i in range(8, 15))
    move += tuple(_copy(16, i) for i in range(8, 16))
    state = (13, -2, 7, 4, -11, 25, 9, 16, -3, 17, -4, 5, 2, -1, 33, 8)
    yield "handoff", state, (copy, move), 16

    # A large subdiagonal produces signed polynomial growth.
    stage = tuple(_copy(8, i) for i in range(4))
    stage += tuple(tuple(int(j == i) - 1_000_000 * int(j + 1 == i)
                         for j in range(8)) + (0,) for i in range(4))
    publish = tuple(_copy(8, i) for i in range(4, 8)) * 2
    yield "wide", (1, 0, 0, 0, -17, 43, 81, -9), (stage, publish), 250
