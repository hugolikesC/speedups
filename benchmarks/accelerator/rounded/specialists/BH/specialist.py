"""Total festival pasta quotes, with credit for all unused food."""


def solve(n, a, b, d, c):
    # The generator bills actual grams plus a flat packing fee per tray.
    # b already includes the ceiling bias. No higher terms are present.
    if n < 2:
        return n * (c[0] + (b // d) * c[2])
    food = n * (2 * c[0] + (n - 1) * c[1]) // 2
    base, b = divmod(b, d)
    trays = n * base

    # A portion is smaller than a tray. With 0 <= b < d and 0 < a < d,
    # count the remaining tray levels by the number of quotes using each.
    while a:
        h, r = divmod(a * n + b, d)
        # From level h down, widths are floor((r + j*d)/a), 0 <= j < h.
        # The first can be zero. Eight quotes need at most two such widths.
        if h <= 2:
            if h:
                trays += r // a
            if h == 2:
                trays += (r + d) // a
            break

        # Sum the integer linear part and transpose the residual again.
        slope, rem = divmod(d, a)
        offset, b = divmod(r, a)
        trays += h * ((h - 1) * slope + 2 * offset) // 2
        n, a, d = h, rem, a
    return food + c[2] * trays
