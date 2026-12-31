"""Small mixed inputs with strict boundaries between records and fields."""

import json


def _encode(value):
    return json.dumps(value, separators=(",", ":")).encode("ascii")


def _batch(label, jobs, answers, sep=b"\n", final=True):
    raw = sep.join(_encode(job) for job in jobs)
    if final:
        raw += sep
    expected = None if answers is None else b"".join(_encode(x) + b"\n" for x in answers)
    return label, raw, expected


def cases():
    match = "sum(x[2] * y[3] for x in a for y in b if x[1] == y[0])"
    column = "sum(x[0] for x in a)"
    triangle = "sum(j for i in range(n) for j in range(i+1))"
    join = ["sum", match, {
        "a": [[0, 1, 3, -1], [0, 1, 3, -1], [8, 2, -2, 0], [0, 5, 6, 0]],
        "b": [[1, 0, 0, -4], [1, 1, 0, 2], [2, 0, 0, 7]],
    }]
    small = ["ranges", triangle, {"n": 5}]
    reverse = ["step", "", [[9, -3], [
        [[0, 1, 1], [1, 0, -2]],
        [[0, 1, 2], [1, 0, -1]],
    ], 5]]
    path = ["walk", "", [[1, 2, 1], [-4, 5, -8],
                         [[0, 0], [0, 1], [1, 4], [0, 4], [0, 4], [2, 5]]]]
    # The join gives 6*(-4+2) - 2*7. The two affine maps are inverses.
    mixed = _batch("mixed", [join, small, reverse, path], [
        -26, 20, [-2, 7], [[0, 0], [1, -4], [1, -6], [2, -2], [2, -2], [1, -14]],
    ])

    limit = 10**15
    state = list(range(-8, 8))
    matrices = [
        [[int(j == (i + 1) % 16) for j in range(16)] + [bias] for i in range(16)]
        for bias in range(-8, 8)
    ]
    # A complete rotation adds -8, then the first matrix adds -8 again.
    rotated = [x - 16 for x in state[1:] + state[:1]]
    wide = _batch("wide", [
        ["step", "", [state, matrices, 17]],
        ["walk", "", [[0], [-1000000], [[0, limit], [0, 0], [0, limit - 1]]]],
        ["ranges", triangle, {"n": limit}],
        ["sum", column, {"a": [[-1000000, 0, 1, 2], [1000000, 0, 1, 2], [5, 1, 2, 3]]}],
    ], [
        rotated, [[0, -(10**21)], [0, 0], [0, 1000000 - 10**21]],
        (limit**3 - limit) // 6, 5,
    ], sep=b"\r\n", final=False)

    empty = _batch("empty", [["walk", "", [[0], [7], []]]], [[]], final=False)
    # The scalar map is its own inverse, so only the parity matters.
    scalar = _batch("scalar", [
        ["step", "", [[-1000000], [[[-1, 1000000]]], 0]],
        ["ranges", triangle, {"n": 0}],
        ["step", "", [[-1000000], [[[-1, 1000000]]], limit - 1]],
    ], [[-1000000], 0, [2000000]], sep=b"\r\n")

    # Flattening these arrays would conceal each of the first three faults.
    ragged = ["step", "", [[1, -1], [[[0, 1], [1, 1, 0, -2]]], 0]]
    pairs = ["walk", "", [[1, 0], [3, -7], [[1, 2], [0], [1, 1, 0]]]]
    rows = ["sum", column, {"a": [[7, 0, 0], [9, 1, 2, 3, 4]]}]
    return (
        mixed, wide, empty, scalar,
        _batch("ragged", [join, path, ragged], None, final=False),
        _batch("pairs", [small, reverse, pairs], None, sep=b"\r\n"),
        _batch("rows", [small, rows, reverse], None),
        _batch("surplus", [small + [0]], None, final=False),
    )
