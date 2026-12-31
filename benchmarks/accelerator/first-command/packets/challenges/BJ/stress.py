"""File-ending cases for the mixed arithmetic batch command."""

import json


def _line(value):
    return json.dumps(value, separators=(",", ":")).encode("ascii")


def _stdout(*answers):
    return b"".join(_line(value) + b"\n" for value in answers)


def _range_line(n):
    return _line(["ranges", "sum(x*x-x for x in range(n))", {"n": n}])


def cases():
    # Even a walk with no queries produces one answer line.
    single = _line(["walk", "", [[0], [-3], []]])

    freight = _line([
        "sum",
        "sum(p[1]*(v[2]-p[2]) for p in packs for v in vans if v[0]==p[0])",
        {"packs": [[2, 3, 7, 0], [2, 3, 7, 0], [5, 2, 4, 0]],
         "vans": [[2, 0, 10, 0], [2, 0, -1, 0], [5, 0, 3, 0]]},
    ])
    gaps = _line(["ranges", "sum(i-j for i in range(n) for j in range(i+1))", {"n": 6}])
    shift = _line(["step", "", [[-2, 4], [[[0, 1, 3], [1, 0, -1]],
                                           [[1, 0, 2], [0, 1, -5]]], 3]])
    trips = _line(["walk", "", [[1, 2, 1, 2], [8, -3, 5, -9],
                                 [[0, 0], [0, 4], [3, 5], [0, 4], [2, 1]]]])
    mixed = b"\n".join((freight, gaps, shift, trips))
    # Each duplicate contributes -15. The other pack contributes -2.
    mixed_out = _stdout(-32, 35, [-5, 8], [[0, 0], [2, 7], [2, -5], [2, 7], [1, 5]])

    t = 10**15
    unit = 10**6
    holds = _line(["walk", "", [[0], [-unit], [[0, t], [0, 0], [0, t]]]])
    fees = _line(["sum", "sum(j[0]*j[1]-j[2] for j in fees)",
                  {"fees": [[unit, -unit, -3, 0], [0, 4, 3, 0]]}])
    ramp = _line(["ranges", "sum(i+1 for i in range(n))", {"n": t}])
    meter = _line(["step", "", [[-unit], [[[1, unit]]], t]])
    wide = b"\r\n".join((holds, fees, ramp, meter))
    wide_out = _stdout([[0, -unit * t], [0, 0], [0, -unit * t]],
                       -unit**2, t * (t + 1) // 2, [(t - 1) * unit])

    # The sum of x(x-1) through n-1 is twice the number of unordered triples.
    full = b"\n".join(_range_line(n) for n in range(128))
    full_out = _stdout(*(n * (n - 1) * (n - 2) // 3 for n in range(128)))

    bad_ticks = _line(["step", "", [[5], [[[1, -2]]], -1]])
    return (
        ("single", single, _stdout([])),
        ("mixed", mixed, mixed_out),
        ("wide", wide, wide_out),
        ("full", full, full_out),
        ("truncated", mixed[:-1], None),
        ("trailing", wide + b"!", None),
        ("negative", b"\r\n".join((single, freight, gaps, bad_ticks)), None),
        ("overfull", full + b"\n" + _range_line(128), None),
    )
