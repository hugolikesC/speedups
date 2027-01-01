"""Four changes of polynomial immediately after a single exceptional index."""


def cases():
    # The setup fee at 2 equals the first operating fee at 3.
    # The next charges rise quadratically despite this match.
    age = ("-", "x", 3)
    running = ("+", 11, ("*", age, age))
    setup = ("if", "==", 0, 1, -2, 11, ("if", ">", 0, 1, -2, running, -1))

    # Two stress weights coincide only at the repeated root. Their product
    # has degree four before it, eight there, and zero from 65536 onward.
    k = 65535
    square = ("*", "x", "x")
    fourth = ("*", square, square)
    peak = ("if", "<=", 1, -2*k, k*k, fourth, -7)
    weight = ("if", "<=", 0, 1, -k, fourth, 5)
    reset = ("*", peak, weight)

    # The final two readings are adjacent exact roots, discriminant one.
    # A linear deduction turns into a fifth-power penalty on the last index.
    n = 10**15
    r = n - 2
    closing = ("if", "<=", 0, 1, -r, ("-", 6, "x"), ("*", fourth, "x"))
    final = ("if", "!=", 1, -2*r - 1, r*(r + 1), -8, closing)

    # A single handover fee precedes the count of ordered assignments
    # to eight distinct slots. The next eight values still equal the fee.
    start = 10**12
    t = start - 1
    arrivals = ("-", "x", ("*", 1000000, 1000000))
    assignments = arrivals
    for j in range(1, 8):
        assignments = ("*", assignments, ("-", arrivals, j))
    active = ("if", ">", 0, 2, 1 - 2*start, ("+", 7, assignments), -3)
    handover = ("if", "<", 4, -8*t, 4*t*t - 1, 7, active)

    return (
        ("setup", 19, setup),
        ("reset", 131072, reset),
        ("closing", n, final),
        ("handover", start + 32, handover),
    )
