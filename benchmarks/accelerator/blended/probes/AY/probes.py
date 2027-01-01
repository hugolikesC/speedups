"""Targeted integer switch and prefix-sum cases."""


def probes():
    n = 10**15
    return (
        # Descending y jumps from 5 to 1, skipping root 3, then hits -2.
        (9, -10, 15, 3,
         ("if", "y", "!=", 1, -1, -6, -2, ("*", "x", ("-", 3, "y")))),

        # A double root occupies three samples. The nested square has
        # only a half-integer root, so its two integer cuts must cancel.
        (16, -2, 5, 5,
         ("if", "y", ">=", -1, -2, -1,
          ("if", "x", "<=", 4, -36, 81, 930, ("-", 7, "x")), -5)),

        # Both factors switch at x=5. Only the quadratic switches at 8.
        # Their product exercises mixed cubic terms and scalar subtraction.
        (14, 2, -1, 3,
         ("*", ("if", "x", "<=", 1, -12, 35,
                ("*", ("+", "y", 1), ("-", "x", 2)), ("-", 11, ("*", "y", "y"))),
          ("if", "y", ">", 0, 1, -2, ("-", 5, "x"), ("+", "x", "y")))),

        # Adjacent integral roots give distinct one-point exceptions.
        # Another correction occurs at the final sample.
        (9, -3, 1, 4,
         ("+", ("if", "x", "==", 1, -7, 12,
                ("if", "x", "==", 0, 1, -3, 8, ("*", ("*", "x", "x"), "y")),
                ("-", 6, ("*", "y", ("*", "y", "y")))),
          ("if", "x", "==", 0, 1, -8, 100, 0))),

        # A nonzero slope still gives constant y=-1. A constant predicate
        # then selects subtraction of a polynomial from that folded value.
        (9, 1, -17, 32,
         ("if", "y", "==", 0, 1, 1,
          ("if", "x", "<", 0, 0, -1, ("-", "y", ("*", "x", ("-", "x", 4))), 0),
          10000)),

        # Strict (x-n)^2 < 4 replaces only the last cube by 7.
        # For m=n//2 the answer is -2*(m*(m+1)//2)**2 + m**3 + 7.
        (n, -1, -1, 2,
         ("if", "x", "<", 1, -2*n, n*n-4, 7, ("*", "y", ("*", "y", "y")))),
    )
