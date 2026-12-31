"""Products of two charges whose cut points nearly coincide."""


def cases():
    # The roots of (x - m)^2 - 1 are m - 1 and the last index.
    # Both ties pay -7 times 3. Only m pays -7 times 11.
    n = 10**15
    m = n - 2
    band = (1, -2 * m, m * m - 1)
    strict = ("*", ("if", "<=", *band, -7, 4),
                   ("if", "<", *band, 11, 3))
    first = ("strict", n, strict, 12 * (n - 3) - 2 * 21 - 77)

    # Shift the inclusive interval [lo, hi] right by one and negate
    # the second parabola. Only lo and hi + 1 belong to just one band.
    n = 10**15 - 1
    lo, hi = 10**14 + 3, 9 * 10**14 + 7
    shifted = ("*", ("if", "<=", 1, -lo - hi, lo * hi, 13, -2),
                    ("if", ">=", -1, lo + hi + 2, -(lo + 1) * (hi + 1), -5, 7))
    both = hi - lo
    total = -65 * both + 91 + 10 - 14 * (n - both - 2)
    second = ("shifted", n, shifted, total)

    # On nonnegative indices, scale times (x^2 - k^2) increases
    # through zero at k. Perturbing by one on either side makes
    # both tests true only at k. The two k-long tails cancel.
    k, scale = 10**9, 10**12 - 1
    c = -scale * k * k
    pinch = ("*", ("if", ">", scale, 0, c + 1, 5, -4),
                  ("if", "<", scale, 0, c - 1, 10, 8))
    third = ("pinch", 2 * k + 1, pinch, -40 * k + 50 + 40 * k)
    return first, second, third
