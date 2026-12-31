"""Total carriage travel for the four weaving-card scale choices."""


def solve(params):
    """Return travel in hundredths of a millimetre for a generated card."""
    n = params["n"]
    origin = params["origin"]
    drift = params["drift"]
    unit = params["unit"]

    if n < 9:
        # The center is a middle row and k is one. All rows permit a cut.
        return n * (2 * origin + drift * (n - 1) + 6 * unit) + 2 * unit * min(n, 7)

    # The constants differ by (4k)^2 - (3k)^2 = 7k^2. Compare against
    # the four ordered stock scales without computing a square root.
    gap = params["long_c"] - params["short_c"]
    if gap == 7:
        k = 1
    else:
        k = 8 * n // 100
        boundary = 7 * k * k
        if gap > boundary:
            k = 9 * n // 100
        elif gap < boundary:
            k = 7 * n // 100
            if gap < 7 * k * k:
                k = 6 * n // 100

    # Both inclusive bands fit. Symmetry gives an average row of
    # -linear/2 and the extra width applies to just the inner 6k+1 rows.
    baseline = 2 * origin - drift * params["linear"]
    return (8 * k + 1) * baseline + (60 * k + 8) * unit
