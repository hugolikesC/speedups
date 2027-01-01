"""Exact cancellation across large terms, intervals and isolated roots."""

import json


def _square(v):
    return ("*", v, v)


def _request(label, n, expr, answer):
    return label, (json.dumps((n, expr)) + "\n").encode("ascii"), answer


def cases():
    n = 10**15
    scale = _square(_square(1000000))

    # The two products differ by one even for u above 10^24. The unit
    # in (u+1)(u-1) - u^2 gives -1 at every index.
    u = ("*", scale, _square(_square("x")))
    unit = ("-", ("*", ("+", u, 1), ("-", u, 1)), _square(u))

    # At the midpoint the linear test is positive by exactly one.
    # Each sign of the charge occurs n/2 times.
    positive = _square(scale)
    negative = ("*", ("-", 0, scale), scale)
    halves = ("if", "<=", 0, 2*n, 1 - n*n, positive, negative)

    # Only r-1 and r+1 contribute. The offsets are -1 and +1, so
    # the opposite charges cancel and leave two adjustments of five.
    r = n - 2
    length = ("*", 100000, _square(100000))
    offset = ("-", ("+", "x", 2), length)
    roots = ("if", "==", -1, 2*r, 1 - r*r,
             ("+", ("*", positive, offset), 5), 0)

    # Sum successive differences of (x-32)^8. Both endpoints are 32^8.
    before = _square(_square(_square(("+", "x", -32))))
    after = _square(_square(_square(("+", "x", -31))))
    steps = ("*", scale, ("-", after, before))

    # One coefficient exceeds the negative limit by one. In the other
    # near miss, multiplying a cancelling difference by x gives degree nine.
    excess = ("if", "<=", 0, 2*n, -n*n - 1, positive, negative)
    degree = ("*", "x", ("-", before, before))
    return (_request("unit", 17, unit, -17),
            _request("halves", n, halves, 0),
            _request("roots", n, roots, 10),
            _request("steps", 64, steps, 0),
            _request("excess", n, excess, None),
            _request("degree", 9, degree, None))
