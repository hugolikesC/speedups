"""Batch fixtures for repeated signed departure charges and exact totals."""

import json


UNIT = 10**6
LIMIT = 10**15
PRODUCT = "sum(x[1] * x[2] * y[1] for x in loads for y in rates if y[0] == x[0])"
TRIANGLE = "sum(j - i for i in range(n) for j in range(i + 1))"


def _lines(rows, ending=b"\n", final=True):
    body = ending.join(json.dumps(row, separators=(",", ":")).encode("ascii") for row in rows)
    return body + ending if final else body


def _valid(label, pairs, ending=b"\n", final=True):
    jobs, answers = zip(*pairs)
    return label, _lines(jobs, ending, final), _lines(answers)


def _uniform(charge):
    queries = ((2, LIMIT), (0, 0), (1, LIMIT - 1), (0, 1), (2, LIMIT), (0, LIMIT))
    job = ("walk", "", ((1, 2, 0), (charge,) * 3, queries))
    answers = tuple(((start + steps) % 3, charge * steps) for start, steps in queries)
    return job, answers


def _residual():
    # The main circuit loses one unit per four steps. Two feeder paths
    # reach station two with respective credits of two million and zero.
    m, t = UNIT, LIMIT
    q = t // 4
    nxt = (1, 2, 3, 0, 5, 2, 5)
    charges = (-m, m, -m, m - 1, m, m, -m)
    queries = ((4, 0), (4, 1), (4, 2), (6, 2), (0, t), (1, t - 1),
               (4, t), (6, t), (3, t - 2), (4, 2))
    answers = ((4, 0), (5, m), (2, 2 * m), (2, 0), (0, -q), (0, m - q),
               (0, 2 * m - q), (0, -q), (1, -q), (2, 2 * m))
    return ("walk", "", (nxt, charges, queries)), answers


def _alternating():
    for index in range(128):
        charge = -UNIT if index % 2 else UNIT
        ticks = LIMIT - index // 2
        job = ("walk", "", ((0,), (charge,), ((0, ticks), (0, 0), (0, ticks))))
        value = charge * ticks
        yield job, ((0, value), (0, 0), (0, value))


def cases():
    m, t = UNIT, LIMIT
    credit = _uniform(m)
    debit = _uniform(-m)
    loads = ((1, m, m, 0),) * 4 + ((0, -m, m, 0), (2, 0, m, 0))
    rates = ((1, -m, 0, 0),) * 3 + ((0, m, 0, 0), (2, -m, 0, 0))
    weighted = ("sum", PRODUCT, {"loads": loads, "rates": rates})
    balanced = ("sum", PRODUCT, {"loads": loads, "rates": ((1, m, 0, 0), (1, -m, 0, 0))})
    triangle = ("ranges", TRIANGLE, {"n": t})
    shift = ("step", "", ((m, -m), (((1, 0, -m), (0, 1, m)),), t))

    # Each tick adds the old first field to the second. Every second tick
    # also credits one unit. The first field starts at minus one unit.
    k = t - 1
    phases = (((1, 0, -m), (1, 1, 0)), ((1, 0, -m), (1, 1, m)))
    shear = ("step", "", ((-m, m), phases, k))
    accrued = (-m * (k + 1), m * (1 + k // 2 - k * (k + 1) // 2))
    even = ("walk", "", ((1, 0), (m, -m), ((0, t), (0, t - 1), (1, t - 1), (1, t))))
    empty = ("walk", "", ((0,), (-m,), ()))

    high = ("walk", "", ((0,), (m + 1,), ((0, 1),)))
    low = ("walk", "", ((0,), (-m - 1,), ((0, 1),)))
    overtime = ("walk", "", ((0,), (-m,), ((0, t), (0, t + 1))))
    missing = ("walk", "", ((1, 0), (m,), ((0, 2),)))

    return (
        _valid("credit", (credit, (weighted, -13 * m**3),
                          (triangle, -(t - 1) * t * (t + 1) // 6),
                          (shift, (m * (1 - t), m * (t - 1))))),
        _valid("debit", ((shear, accrued), (("ranges", TRIANGLE, {"n": 0}), 0),
                         (balanced, 0), debit), b"\r\n", False),
        _valid("residue", (_residual(), (empty, ()), (even, ((0, 0), (1, m), (0, -m), (1, 0)))),
               b"\r\n"),
        _valid("alternating", _alternating(), final=False),
        ("high", _lines((credit[0], weighted, shift, high)), None),
        ("low", _lines((shear, debit[0], low), b"\r\n", False), None),
        ("overtime", _lines((overtime,), final=False), None),
        ("missing", _lines((triangle, missing, balanced), b"\r\n"), None),
    )
