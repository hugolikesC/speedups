"""Simultaneous rotations with shared inputs, offsets and changing phases."""


def _route(*sources):
    return tuple(tuple(int(j == source) for j in range(len(sources))) + (0,)
                 for source in sources)


def _neighbor_swap(i):
    order = list(range(16))
    j = (i + 1) % 16
    order[i], order[j] = order[j], order[i]
    return _route(*order)


def cases():
    yield "swap", (-9, 4), (_route(1, 0),), 1

    # Seven complete turns should preserve every starting value.
    yield "right", (3, -7, 2, 19, 4), (_route(4, 0, 1, 2, 3),), 35

    offset = ((0, -1, 0, 2), (0, 0, 1, -3), (1, 0, 0, 5))
    yield "offset", (5, -2, 7), (offset,), 15

    # The second pair shares a field with the first pair.
    yield "overlap", (3, -2, 8), (_route(1, 0, 2), _route(0, 2, 1)), 11

    meter = (
        (0, 1, 0, 0, 0),
        (0, 0, 1, 0, 0),
        (1, 0, 0, 0, 0),
        (2, -1, 0, 1, 1),
    )
    yield "meter", (-4, 9, 2, 7), (meter,), 20

    # Two destinations copy the old first field. The fourth lags by one tick.
    yield "fanout", (6, -11, 12, 3), (_route(1, 0, 0, 2),), 9

    # A quarter turn written in a nonorthogonal basis.
    skew = ((1, -2, 0), (1, -1, 0))
    yield "skew", (7, -4), (skew,), 23

    initial = (13, -2, 5, 23, -71, 0, 8, 4, -6, 2, 96, -4, 19, 1, -7, 21)
    yield "braid", initial, tuple(_neighbor_swap(i) for i in range(16)), 255
