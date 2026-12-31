"""Exact totals for nested ranges with unequal affine strides."""

from math import comb


def _powers(n):
    """Sums of the first four positive powers over range(n)."""
    first = n * (n - 1) // 2
    second = first * (2 * n - 1) // 3
    return first, second, first * first, second * (3 * n * (n - 1) - 1) // 5


def _ramp(n):
    # Summing z over y gives C(5x+1, 3) - C(3x, 3).
    # Multiply by 2-x and collect the coefficients of each power.
    s1, s2, s3, s4 = _powers(n)
    return (-98 * s4 + 169 * s3 + 65 * s2 - 22 * s1) // 6


def _stairs(n):
    # For T = 1+3y+z the sum of u*(2u+1-T) is C(T+1, 3).
    # Telescope first over z, then over x, retaining both lower limits.
    return sum(
        comb(n + 5 * y + 2, 5) - comb(5 * y + 2, 5) - n * comb(3 * y + 2, 4)
        for y in range(3)
    )


def _split(n):
    total = 0
    for x in range(2):
        for y in range(3 + x):
            # u-y ranges from -y to x+y independently of z and v.
            weight = sum(t * t for t in range(-y, x + y + 1))
            # v*(v-1)*(v-2) = 6*C(v, 3). Sum over v and z.
            total += 6 * weight * (comb(n + 8 * x + 4 * y, 5) - comb(4 * y, 5))
    return total


def _rectangles(n):
    # With A = x+8y and B = 2+3x+y the inner sum is AB(A-B)/2.
    # Expand the cubic and sum independent powers of x and y.
    m = n + 1
    x1, x2, x3, _ = _powers(n)
    y1, y2, y3, _ = _powers(m)
    return (
        -6 * x3 * m - 29 * x2 * y1 + 159 * x1 * y2 + 56 * n * y3
        - 10 * x2 * m - 68 * x1 * y1 + 96 * n * y2
        - 4 * x1 * m - 32 * n * y1
    ) // 2


def cases():
    x, y, z, u, v = (("var", i) for i in range(5))
    ramp = 10**15
    stairs = 10**13 + 59
    split = 10**15 - 7
    rectangles = 10**15 - 1

    offset = ("-", u, y)
    falling = ("*", ("*", v, ("-", v, 1)), ("-", v, 2))

    # Reflection v -> T-1-v reverses the center and preserves the factor.
    stop = ("+", ("+", ("*", 4, y), z), ("*", 2, u))
    center = ("-", ("+", ("*", 2, v), 1), stop)
    delta = ("-", z, u)
    square = ("*", delta, delta)
    odd = ("*", center, ("+", ("*", center, center), ("*", square, square)))

    # Sum the lengths of the last loop as an arithmetic progression in u.
    volume = 0
    for a in range(3):
        for b in range(2 * a):
            for c in range(1 + a):
                length = a + b + c
                volume += length * (1 + b + 2 * c) + length * (length - 1) // 2

    # Only the left endpoint -4x survives pairing opposite seventh powers.
    shift = ("-", y, ("*", 4, x))
    pair = ("*", shift, shift)
    seventh = ("*", ("*", pair, pair), ("*", pair, shift))
    edge = sum((a - 3) * (-4 * a)**7 for a in range(5))

    return (
        (
            "weighted ramp",
            ((ramp,), (1, 2), (0, 3, 1)),
            ("*", ("-", 2, x), z),
            _ramp(ramp),
        ),
        (
            "centered stairs",
            ((stairs,), (3, 0), (0, 1, 2), (1, 0, 3, 1)),
            ("*", u, ("-", ("*", 2, u), ("+", ("*", 3, y), z))),
            _stairs(stairs),
        ),
        (
            "split axes",
            ((2,), (3, 1), (split, 8, 0), (1, 1, 2, 0), (0, 0, 4, 1, 0)),
            ("*", ("*", offset, offset), falling),
            _split(split),
        ),
        (
            "adjacent sizes",
            ((rectangles,), (rectangles + 1, 0), (0, 1, 8), (2, 3, 1, 0)),
            ("-", z, u),
            _rectangles(rectangles),
        ),
        (
            "reflected fibers",
            ((2,), (0, 3), (1, 0, 1), (10**12 + 3, 1, 0, 5), (0, 0, 4, 1, 2)),
            odd,
            0,
        ),
        (
            "silent middle",
            ((1,), (10**14 + 9, 8), (0, 5, 0), (17, 2, 0, 4), (0, 1, 2, 3, 4)),
            ("*", -1000000, ("+", ("*", y, v), u)),
            0,
        ),
        (
            "ragged volume",
            ((3,), (0, 2), (1, 1, 0), (0, 1, 1, 1), (1, 0, 1, 2, 1)),
            -1000000,
            -1000000 * volume,
        ),
        (
            "unpaired endpoint",
            ((5,), (0, 8)),
            ("*", ("-", x, 3), seventh),
            edge,
        ),
    )
