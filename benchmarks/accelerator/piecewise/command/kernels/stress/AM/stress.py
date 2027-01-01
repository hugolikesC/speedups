"""Positive quadratic thresholds reached only at the end of a run."""


def cases():
    # The charge replaces a credit only at 15 and 16. At 14 the
    # product (x+1)(x-14) is exactly zero.
    charge = ("if", ">", 1, -13, -14, ("*", 5, ("-", "x", 11)), -2)

    # The first charged index is half a step beyond the positive root.
    # Scale (2x+1)(2x-r) without moving either root. One of the last
    # five batches has its ordinary per-item rate replaced by a refund.
    m = 200000
    r = 2 * (m - 5) - 1
    scale = 10**24
    k = m - 3
    rate = ("if", "==", 1, -2 * k, k * k, -9, 3)
    late = ("if", ">", 4 * scale, (2 - 2 * r) * scale, -r * scale, rate, 0)
    refund = ("*", ("+", "x", 1), late)

    # At the last index the test is positive by just one unit.
    # Only that observation contributes to the eighth raw moment.
    n = 10**15
    square = ("*", "x", "x")
    fourth = ("*", square, square)
    moment = ("if", ">", 1, 0, 1 - (n - 1)**2, ("*", fourth, fourth), 0)

    # Two matching adjustments apply over the last seven and six slots.
    # Subtraction retains just the charge on the exact boundary day.
    length = 10**12 + 123
    t = length - 7
    offset = -t * (t + 1)
    start = ("if", ">", 1, 1, offset + 1, 97, 0)
    cancel = ("if", ">", 1, 1, offset, 97, 0)
    balance = ("*", ("-", start, cancel), ("+", ("*", 3, "x"), 7))

    return (("charge", 17, charge), ("refund", m, refund),
            ("moment", n, moment), ("balance", length, balance))
