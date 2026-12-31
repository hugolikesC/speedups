"""Cold batches with zero transitions, empty query lists and dormant errors."""

from json import dumps


def _lines(items, sep=b"\n", final=True):
    body = sep.join(dumps(item, separators=(",", ":")).encode("ascii") for item in items)
    return body + sep if final else body


def cases():
    pair_sum = "sum(p[1] * q[2] for p in lots for q in bins if q[0] == p[0])"
    triangle = "sum(j + 1 for i in range(n) for j in range(i + 1))"
    empty_sum = ("sum", pair_sum, {"lots": (), "bins": ((1, 0, 2, 0),)})
    empty_range = ("ranges", triangle, {"n": 0})
    empty_walk = ("walk", "", ((0,), (-1000000,), ()))
    phases = (((0, 1, 2), (1, 0, -1)), ((1, 0, -4), (0, -1, 3)))
    still = ("step", "", ((7, -3), phases, 0))
    zeros = ((2, 0), (2, 0), (1, 0), (0, 0))
    zero_walk = ("walk", "", ((2, 0, 1), (-4, 5, 7), zeros))

    quiet = (empty_walk, still, empty_range, zero_walk, empty_sum)
    quiet_answers = ((), (7, -3), 0, zeros, 0)

    mixed = (
        ("step", "", ((7, -3), phases, 3)),
        ("sum", pair_sum, {"lots": ((4, 2, 0, 0), (4, 2, 0, 0), (1, 3, 0, 0)),
                           "bins": ((4, 0, -3, 0), (1, 0, 2, 0))}),
        empty_walk,
        ("ranges", triangle, {"n": 3}),
        still,
        ("walk", "", ((1, 2, 0, 2), (1, -6, 3, -4),
                      ((3, 0), (3, 1), (3, 2), (1, 3), (3, 0)))),
    )
    mixed_answers = ((-1, -6), -6, (), 10, (7, -3),
                     ((3, 0), (2, -4), (0, -1), (1, -2), (3, 0)))

    packed, packed_answers = [], []
    for value in range(-32, 32):
        packed.append(("step", "", ((value,), (((1, 7),), ((1, -7),)), 0)))
        packed.append(("walk", "", ((0,), (value,), ())))
        packed_answers.extend(((value,), ()))

    initial = (-1000000, 1000000) + tuple(range(-7, 7))
    turns = tuple(
        tuple(tuple(int(col == (row + 1) % 16) for col in range(16)) + (shift,)
              for row in range(16))
        for shift in range(1, 17)
    )
    wide = (
        ("step", "", (initial, turns, 0)),
        ("walk", "", ((0,), (-1000000,), ((0, 0), (0, 10**15), (0, 0)))),
        ("step", "", (initial, turns, 16)),
        empty_walk,
    )
    wide_answers = (initial, ((0, 0), (0, -(10**21)), (0, 0)),
                    tuple(v + 136 for v in initial), ())

    no_phase = ("step", "", ((4,), (), 0))
    bad_link = ("walk", "", ((0, 2), (1, -1), ()))
    bad_row = ("step", "", ((7, -3), (phases[0], ((1, 0, 0), (0, 1))), 0))
    bad_start = ("walk", "", ((1, 0), (4, 5), ((1, 0), (2, 0))))

    return (
        ("quiet", _lines(quiet), _lines(quiet_answers)),
        ("restart", _lines(mixed, b"\r\n", False), _lines(mixed_answers)),
        ("packed", _lines(packed, final=False), _lines(packed_answers)),
        ("wide", _lines(wide, b"\r\n"), _lines(wide_answers)),
        ("noschedule", _lines((empty_walk, still, empty_sum, no_phase), final=False), None),
        ("badlink", _lines((mixed[0], mixed[1], empty_range, bad_link), b"\r\n"), None),
        ("shortrow", _lines((bad_row,)), None),
        ("badstart", _lines((bad_start,), final=False), None),
    )
