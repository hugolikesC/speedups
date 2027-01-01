"""Products of rates at large shifted roots and isolated integer ties."""


def cases():
    cap = 10**30

    # Scale each predicate as far as the coefficient limit allows.
    def square(r, test, yes, no, sign=1):
        a = sign * (cap // (r * r))
        return ("if", test, a, -2 * a * r, a * r * r, yes, no)

    def line(r, test, yes, no):
        b = cap // r
        return ("if", test, 0, b, -b * r, yes, no)

    # Both rates switch on the last sample, with constants exactly at cap.
    last = ("*", square(50, "<=", -17, 9), line(50, "<", 2, -5))

    # Two inclusive linear tests isolate one sample. The concave square
    # peaks halfway to the next sample and never reaches zero on integers.
    r = 199998
    d = 2 * r + 1
    scale = cap // (d * d)
    gate = ("*", line(r, ">=", 1, 0), line(r, "<=", 1, 0))
    rate = ("if", ">=", -4 * scale, 4 * scale * d, -scale * d * d, -91, "x")
    half = ("*", gate, rate)

    # Double roots at n-1 and n isolate the last legal index.
    # The product of two fourth powers reaches degree eight.
    n = 10**15
    pair = ("*", "x", "x")
    fourth = ("*", pair, pair)
    left = square(n - 1, "==", fourth, 0)
    right = square(n, "!=", fourth, -1)
    high = ("*", left, right)

    # A distant linear root leaves the ramp active. Subtracting the base
    # charge cancels everything except the two endpoints.
    start = ("if", "==", cap, 0, 0, -7, 1)
    finish = square(n - 1, ">=", 9, 1, -1)
    ramp = ("if", "<", 0, 1, -cap, ("-", ("*", 13, "x"), 11), -8)
    delta = ("-", ("*", ("*", start, finish), ramp), ramp)
    return (("last", 51, last), ("half", 200000, half),
            ("high", n, high), ("delta", n, delta))
