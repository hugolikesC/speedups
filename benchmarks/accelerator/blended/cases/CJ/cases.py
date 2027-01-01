"""Exact small balances after cancellation across reversed conditions."""


def cases():
    def cube(t):
        return ("*", t, ("*", t, t))

    rows = []
    limit = 10**15
    # Write the same scale in the expression using bounded leaves.
    scale = ("*", 1000, ("*", 10000, ("*", 10000, 10000)))

    # The first payment includes x = k. The second pays only for x < k,
    # since y falls by 10^15 at every step. The remaining cube is 1.
    k = limit - 2
    amount = cube(("+", ("-", "x", scale), 3))
    paid = ("if", "x", "<=", 0, 1, -k, amount, 0)
    refund = ("if", "y", "<=", 0, 1, limit * k - 1, 0, amount)
    rows.append(("One unmatched payment", limit, -limit, 1, 1,
                 ("-", paid, refund), 1))

    # For n = 6h+3, y = h - floor(x/3) changes sign under reflection.
    # Equal square charges cancel in pairs. The unpaired centre pays -3.
    n = limit - 1
    h = n // 6
    sign = ("if", "x", "<", 0, 1, -(n // 2), 1, -1)
    square = ("*", ("*", scale, scale), ("*", "y", "y"))
    rate = ("if", "y", "!=", -1, 0, 0, square, 3)
    rows.append(("Three days at level zero", n, -1, 3 * h + 2, 3,
                 ("*", sign, rate), -3))

    # At even k the line jumps from low to low+3 in one step. The two
    # intervening roots are never visited. The band pays k^3 and -k^3-7.
    k = limit // 5
    low = (5 * k - 1) // 2
    high = low + 3
    payment = ("if", "x", "!=", 0, 1, -k,
               ("-", -7, cube(("-", "x", 1))), cube("x"))
    band = ("if", "y", ">=", -1, low + high, -low * high, payment, 0)
    skipped = ("if", "y", "==", 1, -low - high,
               (low + 1) * (high - 1), cube("y"), 0)
    rows.append(("Two skipped levels between payments", k + 123, 5, -1, 2,
                 ("+", band, skipped), -7))

    # The sign alternates within each pair sharing y. Only the final
    # even index lacks a partner and it meets the reduced rate exactly.
    n = 10**12 + 1
    odd = ("-", "x", ("*", 2, "y"))
    sign = ("-", 1, ("*", 2, odd))
    rate = ("if", "y", "<=", 0, -1, n // 2, 5,
            ("*", ("+", "y", 1), ("+", "y", 1)))
    rows.append(("Final unpaired charge", n, 1, 0, 2,
                 ("*", sign, rate), 5))

    # Consecutive cube differences sum to n^3. The two adjacent roots
    # n-1 and n leave just one in-range deduction of n^3 + floor(-5/2).
    n = limit
    change = ("+", 1, ("*", ("*", 3, "x"), ("+", "x", 1)))
    close = ("if", "x", ">", 1, 1 - 2 * n, n * (n - 1), 0,
             ("+", cube(("+", "x", 1)), "y"))
    rows.append(("Closing day deduction", n, 0, -5, 2,
                 ("-", change, close), 3))

    # Opposite numerators add to -1, so opposite y values add to -1.
    # Thus (2y+1)^3 cancels except at y = 0 and -1, each visited twice.
    # Those four contributions give 2*3 - 2*4.
    central = ("if", "y", "<=", 0, -1, 0, 3, 4)
    factor = ("if", "y", "<", -1, -1, 0, ("*", scale, scale), central)
    balance = cube(("+", ("*", 2, "y"), 1))
    rows.append(("Different rates across zero", 100, -5, 247, 9,
                 ("*", factor, balance), -2))
    return tuple(rows)
