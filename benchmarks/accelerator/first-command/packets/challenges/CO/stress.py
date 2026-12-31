"""Pairs of batches that differ only in the last expression."""

import json
from math import comb


def _lines(jobs, sep=b"\n", newline=True):
    raw = sep.join(json.dumps(job, separators=(",", ":")).encode("ascii") for job in jobs)
    return raw + sep if newline else raw


def cases():
    m = 10**6
    limit = 10**15
    price = "sum(item[1] * band[1] for item in stock for band in rates if band[0] == item[0])"
    bad_price = "sum(item[1] * band[1] for item in stock for band in rates if band[0] == item[4])"
    parts = "sum(piece[0] * piece[1] - piece[2] for piece in parts)"
    stale = "sum(piece[0] * piece[1] - piece[2] for piece in rates)"
    cubes = "sum(i*i*i for i in range(n))"
    nested = "sum((j+1)*(k+1) for i in range(n) for j in range(i+1) for k in range(j+1))"
    unfinished = "sum((j+1)*(k+1) for i in range(n) for j in range(i+1) for k in range(j+1)"
    five = ("sum(e+1 for a in range(n) for b in range(a+1) for c in range(b+1) "
            "for d in range(c+1) for e in range(d+1))")
    six = ("sum(e+1 for a in range(n) for b in range(a+1) for c in range(b+1) "
           "for d in range(c+1) for e in range(d+1) for f in range(e+1))")

    prices = {"stock": ((4, 2, 1, 0), (4, 2, 1, 0), (7, -3, 0, 0)),
              "rates": ((4, 10, 0, 0), (4, -2, 0, 0), (7, 5, 0, 0))}
    invoice = ("sum", price, prices)
    ledger = ("sum", parts, {"parts": ((m, 2, 9, 0), (-m, 2, -10, 0), (0, 0, 0, 0))})
    adjustments = {"parts": ((5, -4, 10, 0), (5, -4, 10, 0))}
    phase = ((1, 1, -2), (0, 1, 3))
    first = (
        ("walk", "", ((1, 2, 0), (3, -6, 4), ((0, 0), (2, 5), (1, 3), (1, 3)))),
        ("step", "", ((2, -1), (phase,), 3)),
        ("ranges", cubes, {"n": 0}),
    )
    # Two stock lots contribute 4 times the net rate. The return subtracts 15.
    first_out = (((0, 0), (1, 8), (1, 1), (1, 1)), (2, 8), 0, 4 * (10 - 2) - 15)

    second = (
        ("step", "", ((m, -m), (phase,), 0)),
        ledger,
        ("walk", "", ((1, 1), (-2, 0), ((0, 0), (0, limit), (1, limit)))),
    )
    # Grouping the last sum by j gives four contributions.
    second_out = ((m, -m), 1, ((0, 0), (1, -2), (1, 0)), 4 + 18 + 36 + 40)
    third = (invoice, ledger)
    prefix = tuple(("ranges", cubes, {"n": i}) for i in range(127))
    # Cubes sum to a squared triangular number. The final e+1 counts
    # nonincreasing six-tuples of values from 0 through 3.
    prefix_out = tuple((i * (i - 1) // 2)**2 for i in range(127))

    return (
        ("rates", _lines(first + (invoice,)), _lines(first_out)),
        ("nested", _lines(second + (("ranges", nested, {"n": 4}),), b"\r\n", False),
         _lines(second_out)),
        ("reuse", _lines(third + (("sum", parts, adjustments),), b"\r\n"),
         _lines((17, 1, -60))),
        ("quota", _lines(prefix + (("ranges", five, {"n": 4}),), newline=False),
         _lines(prefix_out + (comb(9, 6),))),
        ("field", _lines(first + (("sum", bad_price, prices),)), None),
        ("unclosed", _lines(second + (("ranges", unfinished, {"n": 4}),), b"\r\n", False), None),
        ("stale", _lines(third + (("sum", stale, adjustments),), b"\r\n"), None),
        ("depth", _lines(prefix + (("ranges", six, {"n": 4}),), newline=False), None),
    )
