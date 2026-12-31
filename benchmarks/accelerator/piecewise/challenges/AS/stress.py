"""Terminal charges for linear rules near the upper endpoint."""


def _add(terms):
    if len(terms) == 1:
        return terms[0]
    mid = len(terms) // 2
    return "+", _add(terms[:mid]), _add(terms[mid:])


def cases():
    n = 10**15
    last = n - 1
    scale = n + 1
    boundary = scale * last
    before = ("if", "<", 0, -scale, boundary - 1, "x", 0)
    after = ("if", ">=", 0, scale, -boundary - 1, 1_000_000, -5)
    on = ("if", "<=", 0, -scale, boundary, ("*", -3, "x"), ("+", "x", 1))
    excluded = ("if", "==", 0, n, -n*n, ("*", "x", "x"), 4)
    singleton = ("if", "!=", 0, -(10**30), 0, 5, -9)

    # Three distinct charges at the end of an otherwise uniform series.
    m = n - 13
    end = m - 1
    square = ("*", "x", "x")
    fourth = ("*", square, square)
    eighth = ("*", fourth, fourth)
    final_pair = ("if", ">=", 0, -m, m*(end-1), 7, eighth)
    final_three = ("if", "<", 0, m, -m*(end-1), -2, final_pair)
    closeout = ("if", ">", 0, m, -m*(end-3), final_three, -1)

    # Reverse the rate on the final five entries and waive the penultimate one.
    length = n - 1
    h = length - 1
    rate = ("if", ">", 0, n, 1-n*(h-4), -3, 2)
    units = ("if", "!=", 0, -n, n*(h-1), ("+", "x", 6), 0)
    gross = length * (length - 1 + 12)
    rebate = gross - 25*(h+4) + 3*(h+5)

    # Each fee k applies to exactly k indices. A balanced sum uses 95 nodes.
    tiers = _add(tuple(("if", "<", 0, -n, n*(n-k)-1, k, 0)
                       for k in range(1, 25)))
    return (
        ("before", n, before, last),
        ("after", n, after, -5*n),
        ("on", n, on, last*(last+1)//2 - 3*last),
        ("excluded", n, excluded, 4*n),
        ("singleton", 1, singleton, -9),
        ("closeout", m, closeout, end**8 + 8 - m),
        ("rebate", length, ("*", rate, units), rebate),
        ("tiers", n, tiers, 24*25*49//6),
    )
