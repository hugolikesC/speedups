"""Short mixed batches with signed departure costs and exact expected bytes."""

import json


def _lines(items, separator=b"\n", final=True):
    body = separator.join(json.dumps(item, separators=(",", ":")).encode("ascii")
                          for item in items)
    return body + separator if final else body


def cases():
    top = 10**15
    m = 10**6
    # The four departures from 0, 2, 3 and 1 sum to zero.
    balanced = ("walk", "", (
        (2, 0, 3, 1), (m, 1-m, -m, m-1),
        ((0, top), (2, top-1), (3, top-2), (1, 1), (0, 0), (2, 1), (0, top))))
    balance_out = ((0, 0), (0, -m), (0, 0), (0, 1-m), (0, 0), (3, -m), (0, 0))
    invoice = (
        "sum", "sum(item[1] * route[2] for item in loads for route in fees if route[0] == item[0])",
        {"loads": ((4, 3, 0, 0), (4, 3, 0, 0), (5, -2, 0, 0)),
         "fees": ((4, 0, 9, 0), (4, 0, -9, 0), (5, 0, 7, 0))})
    pairs = ("ranges", "sum(i - 2*j for i in range(n) for j in range(i+1))", {"n": 6})
    swap = ("step", "", ((12, -8), (((0, 1, 3), (1, 0, -3)),), top-1))

    # Two prefixes leave opposite unit balances at the same three-state cycle.
    merge = ("walk", "", (
        (2, 3, 4, 4, 5, 6, 4, 7), (m, -m, 1-m, m-1, 12, -5, -7, -m),
        ((0, top-2), (1, top-2), (0, top), (1, top), (5, top),
         (6, top-1), (7, top), (1, 2))))
    merge_out = ((4, 1), (4, -1), (6, 8), (6, 6), (6, -5), (6, 0), (7, -m*top), (4, -1))
    empty = ("walk", "", ((0,), (-1,), ()))
    offset = ("step", "", ((41,), (((1, 29),), ((1, -29),)), top))
    total = ("sum", "sum(z[0] - z[1] for z in stops)",
             {"stops": ((-m, m, 0, 0), (-m, m, 0, 0), (m, -m, 0, 0))})
    triangle = ("ranges", "sum(i for i in range(n))", {"n": top})

    # Opposite unit drifts per lap. Changing the signs preserves destinations.
    half = top // 2
    edges = (1, 0, 3, 2)
    rates = (m, 1-m, -m, m-1)
    questions = ((0, top), (0, top-1), (1, top-1), (2, top), (2, top-1), (3, top-1))
    drift = ("walk", "", (edges, rates, questions))
    reverse = ("walk", "", (edges, tuple(-v for v in rates), questions))
    drift_out = ((0, half), (1, half-1+m), (0, half-m),
                 (2, -half), (3, -half+1-m), (2, -half+m))
    reverse_out = tuple((dest, -cost) for dest, cost in drift_out)

    # 10**15 leaves one departure after complete laps of length three.
    full, answers = [], []
    for i in range(1, 129):
        full.append(("walk", "", ((1, 2, 0), (i, -2*i, i),
                                  ((0, top), (1, top-1), (1, top-2), (2, 2), (0, 0)))))
        answers.append(((1, i), (1, 0), (0, -i), (1, 2*i), (0, 0)))
    limit_batch = _lines(full, final=False)

    negative = ("walk", "", ((1, 0), (m, -m), ((1, top), (0, -1))))
    excessive = ("walk", "", ((0,), (-m-1,), ((0, 1),)))
    short = ("walk", "", ((1, 0), (m,), ((0, 2),)))
    return (
        ("balanced", _lines((balanced, invoice, pairs, swap)),
         _lines((balance_out, -14, 0, (-5, 9)))),
        ("merge", _lines((triangle, merge, offset, total, empty), b"\r\n", False),
         _lines((top*(top-1)//2, merge_out, (41,), -2*m, ()))),
        ("drift", _lines((drift, reverse, drift), b"\r\n"),
         _lines((drift_out, reverse_out, drift_out))),
        ("full", limit_batch, _lines(answers)),
        ("backwards", _lines((balanced, invoice, negative)), None),
        ("overcost", _lines((pairs, drift, excessive), b"\r\n"), None),
        ("missing", _lines((offset, merge, short), final=False), None),
        ("excess", limit_batch + b"\n" + _lines((empty,)), None),
    )
