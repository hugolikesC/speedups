"""Translated triangular ranges with exact answers from counting and symmetry."""

from math import comb


def _falling(variable, degree):
    product = variable
    for shift in range(1, degree):
        product = ("*", product, ("-", variable, shift))
    return product


def _tilted_moment(n):
    # For width w = 8x + 7, the centered square sums to w(w²-1)/3.
    # Reflection replaces x-y by its mean -3(x+1) in this weighted sum.
    # Expand -(x+1)(w³-w) and use power sums over 0 through n-1.
    s1 = n * (n - 1) // 2
    s2 = n * (n - 1) * (2 * n - 1) // 6
    s3 = s1 * s1
    s4 = n * (n - 1) * (2 * n - 1) * (3 * n * n - 3 * n - 1) // 30
    return -(512 * s4 + 1856 * s3 + 2512 * s2 + 1504 * s1 + 336 * n)


def _triangle_difference(n, a):
    # Sum of x-y in row x of width x+a is C(x+1,2) - C(a,2).
    return comb(n + 1, 3) - n * comb(a, 2)


def cases():
    x, y, z, u, v = (("var", i) for i in range(5))
    rows = []

    # Removing the first a rows of a strict triangle leaves widths a..a+n-1.
    # Summing 8! C(y,8) first over y and then over x lifts the order twice.
    t = 10**14 + 29
    n, a = 2 * t + 1, t + 3
    rows.append(("Translated eighth factorial", ((n,), (a, 1)), _falling(y, 8),
                 40320 * (comb(a + n, 10) - comb(a, 10))))

    n = 10**15
    center = ("-", ("*", 2, y), ("+", ("*", 8, x), 6))
    rows.append(("Tilted negative moment", ((n,), (7, 8)),
                 ("*", ("-", x, y), ("*", center, center)), _tilted_moment(n)))

    # Summing z(z-1)(z-2) over z and y yields
    # 6 times [C(a+b+x,5) - C(b,5)] for every x.
    t = 10**12 + 37
    n, a, b = t + 2, 2 * t + 1, t + 4
    answer = 6 * (comb(a + b + n, 6) - comb(a + b, 6) - n * comb(b, 5))
    rows.append(("Two translated stops", ((n,), (a, 1), (b, 0, 1)),
                 _falling(z, 3), answer))

    # The four inner positions are strictly descending in [0, x+3).
    # Choose one extra position in each of three intervening gaps and
    # an ordered pair below v. Sorting the nine choices leaves two orders.
    n = 10**15 - 7
    bounds = ((n,), (3, 1), (0, 0, 1), (0, 0, 0, 1), (0, 0, 0, 0, 1))
    weight = _falling(v, 2)
    for high, low in ((y, z), (z, u), (u, v)):
        weight = ("*", weight, ("-", ("-", high, low), 1))
    rows.append(("Marked gaps in a staircase", bounds, weight, 2 * comb(n + 3, 10)))

    # The two triangles use disjoint coordinates, so their sums multiply.
    t = 10**13 + 9
    n, a, m, b = t + 2, t + 1, t + 1, 2
    bounds = ((n,), (a, 1), (m, 0, 0), (b, 0, 0, 1))
    answer = _triangle_difference(n, a) * _triangle_difference(m, b)
    rows.append(("Independent translated triangles", bounds,
                 ("*", ("-", x, y), ("-", z, u)), answer))

    # The common square of the two inner ranges cancels under swapping.
    # The remaining column has z equal to the width of the y range.
    a = 10**15 - 1
    bounds = ((3,), (a, 8), (a + 1, 8, 0))
    answer = -sum(comb(a + 8 * i + 1, 2) for i in range(3))
    rows.append(("One extra column", bounds, ("-", y, z), answer))

    # For each prefix, reflecting v about the midpoint negates this cube.
    bounds = ((3,), (2, 1), (1, 1, 1), (1, 0, 1, 1), (0, 8, 3, 1, 2))
    width = ("+", ("+", ("*", 8, x), ("*", 3, y)), ("+", z, ("*", 2, u)))
    centered = ("-", ("+", ("*", 2, v), 1), width)
    cube = ("*", centered, ("*", centered, centered))
    rows.append(("Reflected last coordinate", bounds, cube, 0))

    # Only x = 0 is possible. The third loop has stop 8x, independently
    # of the huge second range, even though the summand never mentions z.
    bounds = ((1,), (10**15, 1), (0, 8, 0), (4, 0, 5, 3))
    rows.append(("Hidden empty level", bounds, ("+", _falling(y, 6), ("*", 11, u)), 0))
    return tuple(rows)
