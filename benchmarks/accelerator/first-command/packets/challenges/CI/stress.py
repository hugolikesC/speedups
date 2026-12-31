"""Signed endpoints and atomic failures for a mixed calculation stream."""

from json import dumps


def _encode(value):
    return dumps(value, separators=(",", ":")).encode("ascii")


def _batch(label, jobs, answers=None, *, sep=b"\n", final=True):
    raw = sep.join(map(_encode, jobs))
    if final:
        raw += sep
    expected = None if answers is None else b"".join(_encode(x) + b"\n" for x in answers)
    return label, raw, expected


def cases():
    m = 1_000_000
    limit = 10**15
    match = (
        "sum",
        "sum((p[1]-q[1])*(p[2]+q[2])+p[3]*q[3] for p in loads for q in slots if q[0]==p[0])",
        {"loads": [[-m, m, -m, 1], [-m, m, -m, 1], [m, -m, m, -3], [0, 1, 2, 3]],
         "slots": [[-m, -m, -m, m], [m, m, m, -m], [m, m, m, -m], [0, 0, -2, 0]]},
    )
    triangle = ("ranges", "sum(j-i for i in range(n) for j in range(i+1))", {"n": 6})
    swap = ("step", "", [[m, -m], [[[0, 1, -m], [1, 0, m]]], 3])
    cycle = ("walk", "", [[1, 2, 0], [m, -m, -m],
                          [[0, 0], [0, 1], [1, 2], [2, 3], [2, 4], [1, 2]]])
    # Two pairs at each endpoint. The matching zero key contributes zero.
    signed = _batch(
        "signed", (match, triangle, swap, cycle),
        (-16 * m**2 + 8 * m, -35, [-2 * m, 2 * m],
         [[0, 0], [1, m], [0, -2 * m], [2, -m], [0, -2 * m], [0, -2 * m]]),
        final=False,
    )

    strict = (
        "sum", "sum(x[1]*y[1] for x in limits for y in samples if y[0]<x[0])",
        {"limits": [[-m, m, 0, 0], [1 - m, -m, 0, 0], [m, m, 0, 0]],
         "samples": [[-m, m, 0, 0], [-m, m, 0, 0], [1 - m, -m, 0, 0],
                     [m - 1, -m, 0, 0], [m, m, 0, 0]]},
    )
    reset = ("step", "", [[m, -m], [[[m, -m, -1], [-m, m, 1]],
                                   [[1, 1, -m], [0, 0, m]]], 3])
    stay = ("walk", "", [[1, 1], [-m, m], [[0, 2], [1, 0], [0, limit]]])
    empty = ("ranges", "sum(i*i for i in range(n))", {"n": 0})
    # Only the middle limit has a nonzero subtotal. The first walk hop
    # costs two million less than each subsequent hop.
    cutoffs = _batch(
        "cutoffs", (stay, reset, strict, empty),
        ([[1, 0], [1, 0], [1, (limit - 2) * m]],
         [-2 * m**2 - 1, 2 * m**2 + 1], -2 * m**2, 0),
        sep=b"\r\n",
    )

    product = "sum(z[0]*z[1]*z[2]*z[3] for z in terms)"
    minus = [m, m, m, -m]
    plus = [m, -m, -m, m]
    wide = ("sum", product, {"terms": [minus, minus, [m, m, m, 1]]})
    small = ("sum", product, {"terms": [plus, [1, -1, 1, 1], minus]})
    products = _batch("products", (wide, small), (-(2 * m - 1) * m**3, -1))

    def threshold(key, factor, last):
        return (
            "sum", "sum(v[1]*w[1] for v in cuts for w in bins if w[0]<=v[0])",
            {"cuts": [[key, factor, 0, last]],
             "bins": [[-m, m, 1, 0], [m, -m, 2, 0], [-m, 1, 3, 0]]},
        )

    # The inclusive subtotal alternates between m + 1 and 1.
    jobs = tuple(threshold(m, i - m, m) if i % 2 else threshold(-m, m - i, -m)
                 for i in range(128))
    totals = tuple(i - m if i % 2 else (m - i) * (m + 1) for i in range(128))
    full = _batch("full", jobs, totals, sep=b"\r\n", final=False)

    low = threshold(-m - 1, m, -m)
    high = threshold(m, -m, m + 1)
    coefficient = ("step", "", [[0], [[[-m - 1, 0]]], 1])
    unvisited = ("walk", "", [[0, 1], [-m, m + 1], [[0, 1]]])
    return (
        signed, cutoffs, products, full,
        _batch("lowrow", (jobs[0], cycle, triangle, low), final=False),
        _batch("highrow", (reset, wide, jobs[1], high), sep=b"\r\n"),
        _batch("coefficient", (coefficient,)),
        _batch("unvisited", (unvisited, small)),
    )
