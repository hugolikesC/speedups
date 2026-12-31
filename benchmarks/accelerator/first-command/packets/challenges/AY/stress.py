"""Boundary-sensitive command batches with analytically derived totals."""

import json


def _line(value):
    return json.dumps(value, separators=(",", ":")).encode("ascii")


def _valid(label, pairs, separator, terminated):
    raw = separator.join(_line(job) for job, _ in pairs)
    if terminated:
        raw += separator
    expected = b"".join(_line(answer) + b"\n" for _, answer in pairs)
    return label, raw, expected


def _pair(op, tied=False):
    if tied:
        loads = ((0, 2, 0, 0), (0, 2, 0, 0), (0, -1, 0, 0))
        rates = ((0, -3, 0, 0), (0, -3, 0, 0), (0, 7, 0, 0), (0, 7, 0, 0))
        below, equal, above = 0, 3 * 8, 0
    else:
        loads = ((0, 2, 0, 0), (5, -1, 0, 0), (-2, 3, 0, 0), (0, 2, 0, 0))
        rates = ((5, 3, 0, 0), (0, 4, 0, 0), (0, 4, 0, 0), (-2, 7, 0, 0))
        # At keys -2, 0, 5 the grouped weights are (3,4,-1) and (7,8,3).
        below = 4 * 7 - (7 + 8)
        equal = 3 * 7 + 4 * 8 - 3
        above = 3 * (8 + 3) + 4 * 3
    totals = {"<": below, "<=": below + equal, "==": equal,
              "!=": below + above, ">": above, ">=": above + equal}
    source = f"sum(u[1]*v[1] for u in loads for v in rates if v[0] {op} u[0])"
    return ("sum", source, {"loads": loads, "rates": rates}), totals[op]


def _chains():
    limit = 1_000_000
    data = {
        "heads": ((-limit, 2, 0, 0), (0, -3, 0, 0), (-limit, 2, 0, 0), (limit, 4, 0, 0)),
        "mids": ((0, 7, 0, 0), (0, 5, -limit, 0), (0, -2, limit, 0), (0, 7, 0, 0)),
        "tails": ((0, -4, 0, limit), (0, 5, 0, -limit), (0, 3, 0, 0), (0, -4, 0, limit)),
    }
    # One product per middle key, combining the allowed heads and tails.
    versions = (
        (">", ">", 4 * 14 * -8),
        (">=", ">", 4 * 5 * -5 + 1 * 14 * -8),
        (">", ">=", 4 * 14 * -5 + 1 * -2 * -8),
        (">=", ">=", 4 * 5 * 0 + 1 * 14 * -5 + 5 * -2 * -8),
    )
    return tuple((("sum", f"sum(a[1]*b[1]*c[1] for a in heads for b in mids if b[2] {left} a[0] "
                         f"for c in tails if c[3] {right} b[2])", data), total)
                 for left, right, total in versions)


def cases():
    narrow = ("ranges", "sum(i-j+1 for i in range(n) for j in range(i))", {"n": 4})
    wide = ("ranges", "sum(i-j+1 for i in range(n) for j in range(i+1))", {"n": 4})
    flip = ("step", "", ((5, 5), (((0, 1, 1), (1, 0, -1)),), 3))
    trips = ("walk", "", ((1, 2, 1), (4, -4, 4), ((0, 0), (0, 3), (1, 2), (0, 3))))
    first = (_pair("<"), (narrow, 16), (flip, (6, 4)),
             (trips, ((0, 0), (1, 4), (1, 0), (1, 4))), _pair("<="))

    limit = 10**15
    hold = ("walk", "", ((0,), (-1000000,), ((0, 0), (0, limit), (0, limit - 1))))
    turn = ("step", "", ((7, 3), (((1, 0, 1), (0, 1, -1)),
                                   ((0, 1, 0), (1, 0, 0))), limit - 1))
    second = ((hold, ((0, 0), (0, -10**21), (0, -10**21 + 1000000))),
              _pair(">"), (turn, (3, 7)), (wide, 20), _pair(">="))

    ops = ("<", ">=", "==", "!=", ">", "<=")
    repeat = tuple(_pair(ops[i % 6], (i // 6) % 2 == 1) for i in range(128))
    prefix = [_line(job) for job, _ in first]
    negative = _line(("step", "", ((0,), (((1, 1),),), -1)))
    bad_row = _line(("sum", first[0][0][1],
                     {"loads": ((0, 1, 0),), "rates": ((0, 2, 0, 0),)}))
    bad_start = _line(("walk", "", ((1, 0), (3, -2), ((2, 1),))))
    return (
        _valid("less", first, b"\n", True),
        _valid("greater", second, b"\r\n", False),
        _valid("partition", repeat, b"\r\n", True),
        _valid("chain", _chains(), b"\n", False),
        ("ticks", b"\n".join(prefix + [negative]) + b"\n", None),
        ("width", b"\r\n".join(prefix[:3] + [bad_row]), None),
        ("index", b"\n".join([bad_start, prefix[0]]), None),
        ("suffix", b"\r\n".join([prefix[0], prefix[1] + b"[]", prefix[2]]) + b"\r\n", None),
    )
