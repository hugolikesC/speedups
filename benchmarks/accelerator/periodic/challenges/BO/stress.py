"""Sparse integer updates that mix every input into every output in two ticks."""


def _row(d, slots, weights, offset=0):
    row = [0] * d
    for slot, weight in zip(slots, weights):
        row[slot] = weight
    return tuple(row) + (offset,)


def _lanes(weights, offsets):
    # Output (i, j) reads (j, k) for all k. Two steps reach every (k, l).
    n = len(weights)
    return tuple(_row(n*n, range(j*n, j*n + n), w, offsets[i*n + j])
                 for i, w in enumerate(weights) for j in range(n))


def cases():
    # Add and subtract in pairs, then across pairs.
    horizontal = ((1, 1, 0, 0, 0), (1, -1, 0, 0, 0),
                  (0, 0, 1, 1, 0), (0, 0, 1, -1, 0))
    vertical = ((1, 0, 1, 0, 0), (0, 1, 0, 1, 0),
                (1, 0, -1, 0, 0), (0, 1, 0, -1, 0))
    yield "butterfly", (3, -1, 4, 2), (horizontal, vertical), 2

    # One sparse affine step has a dense square. A third tick follows.
    square = ((1, -2, 0, 0, 5), (0, 0, -1, 3, -2),
              (2, 1, 0, 0, -1), (0, 0, 1, -1, 4))
    yield "square", (2, -1, 3, -4), (square,), 3

    # Two routes to the same column partially cancel in each output.
    slots = tuple(range(7)) * 2
    local = tuple(_row(7, slots[i:i+3], (1, -2, 1), i - 3) for i in range(7))
    stride = tuple(_row(7, slots[i:i+5:2], (3, -2, 1), -i) for i in range(7))
    yield "overlap", (4, 1, -8, 6, 2, -5, 3), (local, stride), 5

    # The first pair becomes dense. After four ticks only the diagonal survives.
    a = ((1, 2, 0, 0, 0), (1, -1, 0, 0, 0),
         (0, 0, 1, 2, 0), (0, 0, 1, -1, 0))
    b = ((1, 0, -1, 0, 0), (0, 1, 0, -1, 0),
         (-1, 0, -1, 0, 0), (0, -1, 0, -1, 0))
    yield "echo", (2, -3, 5, 7), (a, b, b, a), 131

    # Each row combines three sources, then two disjoint sets of three.
    block = ((1, 2, -1), (3, -1, 2), (-2, 4, 3))
    triples = tuple(_row(6, range(3*i, 3*i + 3), tuple((i + 1)*x for x in w), i - j)
                    for i in range(2) for j, w in enumerate(block))
    pairs = tuple(_row(6, (j, j + 3), (j + 1, (1 - 2*i)*(5 - j)), 2*i - j)
                  for i in range(2) for j in range(3))
    yield "uneven", (-3, 6, 13, -7, 0, 1), (triples, pairs), 31

    # The dense linear part has rank one and squares to zero.
    groups = tuple(_row(9, range(3*i, 3*i + 3), (-1, -1, 2))
                   for i in range(3) for _ in range(3))
    totals = tuple(_row(9, range(j, 9, 3), (1, 1, 1), (3*i + j + 1)**2 - 12)
                   for i in range(3) for j in range(3))
    yield "nilpotent", (7, 1, -2, 4, 6, -8, 5, 0, 9), (groups, totals), 42

    weights = ((1_000_000, -999999, -1), (999999, -999998, 1), (-1, -999999, 1_000_000))
    heavy = _lanes(weights, (1_000_000, 3, -4, 7, 2, -1_000_000, -9, 8, 1))
    yield "heavy", (1, 2, -9, 0, 3, -4, 7, 11, 6), (heavy,), 127

    # Every phase changes coefficients while leaving the support unchanged.
    phases = []
    for phase in range(1, 17):
        weights = tuple(tuple(phase if i == j else -j - 1 for j in range(4))
                        for i in range(4))
        offsets = tuple((j - i)*phase + 1 for i in range(4) for j in range(4))
        phases.append(_lanes(weights, offsets))
    yield "wide", tuple(2*i - 15 for i in range(16)), tuple(phases), 255
