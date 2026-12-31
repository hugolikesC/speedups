"""Signed price adjustments for two consecutive slots."""


def cases():
    bound = 10**30
    half = bound // 2
    scale = 700_000_000_000_000
    offset = scale - 1
    return (
        # The double root at zero gives -13, then the ordinary price is 21.
        ("opening", ("if", "==", bound, 0, 0, -13, ("*", 7, ("+", 2, "x"))), 8),

        # Both tests select only the final slot. The products are 0*19 and 3*(-11).
        ("closing",
         ("*", ("if", "==", -half, bound, -half, ("-", 4, "x"), 0),
               ("if", "==", bound, 1 - bound, -1, -11, 19)),
         -33),

        # The square vanishes just before one. At one it equals 1.
        # Both indices solve x*x - x == 0, giving prices 5 and 8.
        ("fractional",
         ("if", "==", scale*scale, -2*scale*offset, offset*offset, -1000000,
          ("if", "!=", 1, -1, 0, -12, ("+", 5, ("*", 3, "x")))),
         13),
    )
