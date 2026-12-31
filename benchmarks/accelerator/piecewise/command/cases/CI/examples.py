def _mask(center, radius):
    # Transmission numerator with fixed denominator 2 times radius squared.
    offset = ("-", "x", center)
    square = ("*", radius, radius)
    return ("if", "<", 1, -2 * center, center * center - radius * radius,
            ("+", square, ("*", offset, offset)), ("*", 2, square))


def cases():
    # Sum brightness before normalization for a triangular raster.
    # Three horizontal shading masks overlap on exactly one row.
    pixels = ("+", ("*", 2, "x"), 1)
    a = _mask(53333, 45678)
    b = _mask(110000, 65000)
    c = _mask(148060, 49051)
    raster = ("*", ("*", pixels, a), ("*", b, c))

    # Total billing units across all contiguous reads of a petabyte file.
    # Byte x belongs to (x+1)(n-x) reads. Retrieval, transit and cache
    # credits each depend on a different span of byte positions.
    n = 10**15
    size = ("*", 100000, ("*", 100000, 100000))
    reads = ("*", ("+", "x", 1), ("-", size, "x"))
    p, q = n // 5, 4 * n // 5
    r, s = n // 2 - 1, n - 5
    u, v = n - 43, n - 1
    retrieval = ("if", "<=", 1, -p - q, p * q, 20, 4)
    transit = ("if", ">=", 1, -r - s, r * s, 7, 3)
    credit = ("if", ">", -1, u + v, -u * v, -2, 0)
    archive = ("*", reads, ("+", retrieval, ("+", transit, credit)))
    return (("raster", 200000, raster), ("archive", n, archive))
