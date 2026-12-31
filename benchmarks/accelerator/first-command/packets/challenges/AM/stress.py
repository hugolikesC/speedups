"""Mixed command batches with changes in vector and graph dimensions."""

import json


def _encode(value):
    return json.dumps(value, separators=(",", ":")).encode("ascii")


def _batch(label, pairs, sep=b"\n", final=True):
    raw = sep.join(_encode(request) for request, _ in pairs)
    if final:
        raw += sep
    output = None
    if all(answer is not None for _, answer in pairs):
        output = b"".join(_encode(answer) + b"\n" for _, answer in pairs)
    return label, raw, output


def _rotation(offsets):
    width = len(offsets)
    rows = []
    for i, offset in enumerate(offsets):
        row = [0] * width
        row[(i + 1) % width] = 1
        rows.append(row + [offset])
    return rows


def _turn(width, ticks, variant=0):
    initial = [j - width // 2 + variant for j in range(width)]
    offsets = [1 if (j + variant) % 3 else -2 for j in range(width)]
    request = ("step", "", (initial, [_rotation(offsets)], ticks))
    # Each field passes through every offset once per complete rotation.
    turns, tail = divmod(ticks, width)
    drift = turns * sum(offsets)
    twice = offsets + offsets
    answer = [initial[(i + tail) % width] + drift + sum(twice[i:i + tail])
              for i in range(width)]
    return request, answer


def _calendar(ticks):
    # Each injection follows the same original field around the ring.
    initial = list(range(16))
    injections = [1_000_000, -1_000_000] + list(range(-4, 10))
    schedule = []
    for day, amount in enumerate(injections):
        offsets = [0] * 16
        offsets[15 - day] = amount
        schedule.append(_rotation(offsets))
    rounds, tail = divmod(ticks, 16)
    answer = initial[tail:] + initial[:tail]
    answer[(-tail) % 16] += rounds * sum(injections) + sum(injections[:tail])
    return ("step", "", (initial, schedule, ticks)), answer


def _exchange(ticks):
    swap = [[0, 1, 2], [1, 0, -1]]
    add = [[1, 0, 7], [0, 1, -4]]
    # Four updates add four to both fields.
    rounds, tail = divmod(ticks, 4)
    x, y = ((3, -2), (0, 2), (7, -2), (0, 6))[tail]
    return ("step", "", ([3, -2], [swap, add], ticks)), [x + 4 * rounds, y + 4 * rounds]


def cases():
    big = 10**15
    join = (
        ("sum", "sum(job[1]*part[2]+job[3] for job in orders for part in supplies if part[0]==job[0])",
         {"orders": [[1, 2, 0, -3], [1, 2, 0, -3], [2, -4, 0, 2], [3, 9, 0, 1]],
          "supplies": [[1, 0, 5, 1], [2, 0, 0, -1], [1, 0, -1, 0], [4, 0, 1_000_000, 99]]}),
        2 * (7 - 5) + 2,
    )
    row = [-1_000_000, 1_000_000, 1_000_000, 1_000_000]
    product = (
        ("sum", "sum(unit[0]*unit[1]*unit[2]*unit[3] for unit in costs)",
         {"costs": [row, [0, 0, 0, 0], row]}),
        -2 * 10**24,
    )
    triangle = ("ranges", "sum(i-j+1 for i in range(n) for j in range(i+1))", {"n": 5}), 35
    odds = ("ranges", "sum(2*k+1 for k in range(n))", {"n": big}), big * big
    zero = ("ranges", "sum(2*k+1 for k in range(n))", {"n": 0}), 0

    # The loop through 3, 1 and 4 has zero total departure cost.
    route = (
        ("walk", "", ([2, 4, 3, 1, 3], [6, -2, 0, 5, -3],
                      [[0, 0], [0, 1], [0, 2], [0, 3], [0, 4], [0, 5],
                       [0, big], [1, big], [3, 2], [0, 3]])),
        [[0, 0], [2, 6], [3, 6], [1, 11], [4, 9], [3, 6],
         [4, 9], [4, -2], [4, 3], [1, 11]],
    )
    alone = ("walk", "", ([0], [-1_000_000], [[0, big], [0, 0]])), [[0, -10**21], [0, 0]]
    idle = ("walk", "", ([0], [0], [])), []
    many = []
    for variant in range(8):
        for low in range(1, 9):
            for width in (17 - low, low):
                ticks = (0, 1, width - 1, width, width + 1,
                         2 * width + 3, 3 * width - 1, 5 * width + 1)[variant]
                many.append(_turn(width, ticks, variant - 3))

    bad_width = ("step", "", ([2], [[[1, 0, -1]]], 1)), None
    oversized = ("step", "", ([0] * 17, [_rotation([1] * 17)], 1)), None
    negative = ("step", "", ([1, 2], [[[1, 0, 1], [0, 1, 2]]], -1)), None
    bad_start = ("walk", "", ([0], [3], [[1, 0]])), None
    return (
        _batch("mixed", [_turn(16, 19), join, _turn(1, 0), route, triangle,
                         _exchange(3), idle, _turn(16, 19)], b"\r\n", False),
        _batch("limits", [alone, _calendar(big - 5), odds, _turn(1, big),
                          product, _turn(15, 0), zero, route]),
        _batch("zigzag", many, final=False),
        _batch("phases", [_exchange(0), _turn(16, 1), _exchange(big - 1),
                          _calendar(17), _exchange(4), _turn(16, 0), _exchange(3)], b"\r\n"),
        _batch("rowwidth", [_turn(2, 7), _turn(16, 9), bad_width]),
        _batch("oversize", [triangle, _turn(1, 1), _turn(16, 1), oversized], b"\r\n", False),
        _batch("negative", [_turn(15, 17), negative, _turn(1, 2)], final=False),
        _batch("badstart", [route, _exchange(4), bad_start, alone]),
    )
