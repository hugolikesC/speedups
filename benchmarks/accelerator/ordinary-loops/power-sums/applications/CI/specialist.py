"""Sum the cubed squared radius over an integer rectangle."""


def _scaled_means(start, length):
    """Return 12, 240 and 1344 times the means of x², x⁴ and x⁶."""
    # Write 2*x = c + u, where c is twice the interval's midpoint.
    # The offsets u run from 1-length to length-1 in steps of two.
    # Odd powers cancel. The sums of u², u⁴ and u⁶ are length times
    # d/3, e/15 and f/21. To verify, start at lengths 1 and 2 and
    # extend by two, adding just the offsets ±(length+1).
    c = 2 * start + length - 1
    z = c * c
    d = length * length - 1
    e = d * (3 * d - 4)
    f = d * (e - 8 * d + 16)

    # Expand each even power of (c + u)/2 and retain its scale.
    second = 3 * z + d
    fourth = 15 * z * (z + 2 * d) + e
    sixth = 21 * z * (z * (z + 5 * d) + e) + f
    return second, fourth, sixth


def total(x0, x1, y0, y1):
    """Use two fixed-size moment calculations regardless of the area."""
    width = x1 - x0
    height = y1 - y0
    if width <= 0 or height <= 0:
        return 0
    x2, x4, x6 = _scaled_means(x0, width)
    y2, y4, y6 = _scaled_means(y0, height)

    # The rectangle makes each mixed mean a product of axis means.
    # In (x² + y²)³ the pure terms have divisor 1344 and the mixed
    # terms have divisor 240 * 12 / 3 = 960. Multiply by the area
    # before the single exact division by their common multiple.
    scaled = 5 * (x6 + y6) + 7 * (x4 * y2 + x2 * y4)
    return width * height * scaled // 6720
