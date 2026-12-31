"""Exact nested sums with independent ranges between dependent ones."""

from math import comb


def _product(first, *rest):
    for factor in rest:
        first = ("*", first, factor)
    return first


def _triangle(n):
    # For c <= a < n, summing a+1-c over a gives C(n+1-c, 2).
    # Convolution with C(c, j) gives C(n+2, j+3). Use c² = 2*C(c, 2) + c.
    first = comb(n + 2, 4)
    return comb(n + 2, 3), first, first + 2 * comb(n + 2, 5)


def cases():
    n = 10**15 - 1
    m = n + 1
    a, b, c, d, e = (("var", i) for i in range(5))
    result = []

    # The strict triple e < c < a leaves four nonnegative gaps summing
    # to n-3. Weighting three gaps by gap+1 splits each into two parts.
    # Seven parts give C(n+3, 6). Sum (b-d)² separately over d = 0,1,2.
    diff = ("-", b, d)
    square_sum = m * (m - 1) * (2 * m - 1) // 6
    free_weight = 3 * square_sum - 6 * comb(m, 2) + 5 * m
    result.append((
        "interleaved gaps",
        ((n,), (m, 0), (0, 1, 0), (3, 0, 0, 0), (0, 0, 0, 1, 0)),
        _product(("-", a, c), ("-", c, e), ("+", e, 1), diff, diff),
        comb(n + 3, 6) * free_weight,
    ))

    # The last loop sums consecutive odd numbers to (8*c+d)².
    # Expand this square against the moments of the two weighted triangles.
    x0, x1, x2 = _triangle(n)
    y0, y1, y2 = _triangle(m)
    result.append((
        "two branches merge",
        ((n,), (m, 0), (1, 1, 0), (1, 0, 1, 0), (0, 0, 0, 8, 1)),
        _product(("-", ("+", a, 1), c), ("-", ("+", b, 1), d),
                 ("+", ("*", 2, e), 1)),
        64 * x2 * y0 + 16 * x1 * y1 + x0 * y2,
    ))

    # The six factors equal 720*C(d+6, 6). Summing over d <= c <= a
    # raises both binomial indices three times. The unused b gives m copies.
    result.append((
        "silent middle range",
        ((n,), (m, 0), (1, 1, 0), (1, 0, 0, 1)),
        _product(*(("+", d, i) for i in range(1, 7))),
        720 * m * comb(n + 8, 9),
    ))

    # Exchange (a,b) with (c,d). This preserves the e range and negates
    # the product. Count each triangle and sum its inner coordinate.
    pairs = comb(n + 1, 2)
    inner = comb(n + 1, 3)
    step = ("+", e, 1)
    result.append((
        "reflected branches",
        ((n,), (1, 1), (n, 0, 0), (1, 0, 0, 1), (1, 0, 1, 0, 1)),
        ("-", _product(("-", a, c), step, step, step, step), 1),
        -pairs * (pairs + 2 * inner),
    ))

    # No row of coefficients is identically zero. Yet c can only be zero,
    # making range(8*c) empty no matter how many a and b pairs there are.
    result.append((
        "hidden empty loop",
        ((n,), (1, 1), (1, 0, 0), (0, 0, 0, 8), (1, 0, 1, 0, 1)),
        -1000000,
        0,
    ))

    # Summing c-4*a for 0 <= c < 8*a gives -4*a. Over b = 0,1,2 the
    # sixth powers of -3,-1,1 sum to 731.
    shift = ("-", ("*", 2, b), 3)
    result.append((
        "half step bias",
        ((n,), (3, 0), (0, 8, 0)),
        _product(("-", c, ("*", 4, a)), shift, shift, shift, shift, shift, shift),
        -4 * 731 * comb(n, 2),
    ))

    # A small nonuniform case. The forward differences telescope in d.
    next_d = ("+", d, 1)
    cube_change = ("-", _product(next_d, next_d, next_d), _product(d, d, d))
    result.append((
        "late side input",
        ((5,), (1, 2), (4, 0, 0), (1, 0, 2, 1)),
        ("*", ("-", a, c), cube_change),
        sum((i - k) * (1 + 2 * j + k) ** 3
            for i in range(5) for j in range(1 + 2 * i) for k in range(4)),
    ))

    # Reflect d < b < a in 0..4, reversing the order. Then a+d-4
    # changes sign and b averages 2 over the ten triples. Summing 2*c+1
    # gives n² copies of their residual.
    offset = ("-", e, c)
    result.append((
        "independent odd widths",
        ((5,), (0, 1), (n, 0, 0), (0, 0, 1, 0), (1, 0, 0, 2, 0)),
        ("+", _product(("-", ("+", a, d), 4), offset, offset, offset, offset),
         ("*", -1000000, ("-", b, 1))),
        -1000000 * comb(5, 3) * n * n,
    ))

    return result
