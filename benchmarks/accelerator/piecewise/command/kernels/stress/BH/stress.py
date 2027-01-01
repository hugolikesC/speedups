"""Short spans of degree eight, including opposite charges on adjacent days."""


def _square(term):
    return ("*", term, term)


def _eighth(term):
    return _square(_square(_square(term)))


def cases():
    # Only the third sample contributes. There is no fourth sample.
    u = _square(("-", "x", 1_000_000))
    short = ("*", ("*", "x", ("-", "x", 1)), ("*", u, _square(u)))

    # The three days strictly inside the window have one rate. The two
    # boundary days each have a negative rate for just one day.
    m = 98_311
    edge = ("if", "==", 1, -2*m, m*m-4, -2, 0)
    rate = ("if", "<", 1, -2*m, m*m-4, 7, edge)
    rims = ("*", rate, _eighth("x"))

    # A double root singles out the last valid index at maximum length.
    h = 10**15 - 1
    last = ("if", "!=", 1, -2*h, h*h, 0, ("*", -999_983, _eighth("x")))

    # Half-integer roots admit only t and t+1. The second charge reverses
    # the first with a one-unit adjustment, leaving a tiny signed sum.
    t = 300_000_000_000_000
    reversal = ("-", 1, _eighth(("-", "x", 1)))
    charge = ("if", ">=", 0, 1, -t-1, reversal, _eighth("x"))
    pair = ("if", "<=", 4, -8*t-4, (2*t-1)*(2*t+3), charge, 0)

    return (
        ("vanishing", 3, short),
        ("rims", 196_613, rims),
        ("terminal", h+1, last),
        ("cancellation", 2*t, pair),
    )
