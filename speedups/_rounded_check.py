"""Check rounded sums independently using binomial interpolation on a triangular grid."""
from math import comb

POWERS = tuple((degree - j, j) for degree in range(4) for j in range(degree + 1))


def weight(x, y, c):
    return sum(z * x**i * y**j for z, (i, j) in zip(c, POWERS) if z)


def _choose(x, i):
    # The interpolation grid can involve negative formal coordinates.
    if i == 0:
        return 1
    if i == 1:
        return x
    if i == 2:
        return x*(x-1)//2
    return x*(x-1)*(x-2)//6


def _interpolate(f):
    # Forward differences in two directions on x + y <= 3.
    table = {(x, y): f(x, y) for x, y in POWERS}
    return {(i, j): sum((-1)**(i+j-u-v) * comb(i, u) * comb(j, v) * table[u, v]
                         for v in range(j+1) for u in range(i+1))
            for i, j in POWERS}


def oracle(n, a, b, d, c):
    """Compute a cubic weight over a line by counting horizontal strips."""
    result, sign = 0, 1
    def f(x, y):
        return weight(x, y, c)
    while n:
        # Make the next denominator at most half as large. For a negative
        # residual, floor(-w/d) = -floor((w + d - 1)/d) on integer w.
        slope, r = divmod(a, d)
        direction = 1
        if 2*r > d:
            slope, r, b, direction = slope + 1, d - r, d - 1 - b, -1
        offset, rem = divmod(b, d)
        height = (r*(n-1)+rem)//d
        terms = _interpolate(lambda x, y: f(x, slope*x + direction*(y + offset)))
        # At the top of the rectangle the second binomial factor is
        # constant. The first factor sums to the next binomial.
        result += sign * sum(z * comb(n, i+1) * comb(height, j)
                             for (i, j), z in terms.items() if z)
        if not height:
            break
        strip = [(j-1, i+1, z) for (i, j), z in terms.items() if j and z]
        if not strip:
            break
        # Moving down one row takes a difference in y. Summing over
        # the columns before the first crossing adds one to the x order.
        def f(x, y, coefficients=strip):
            return sum(z * _choose(x, i) * _choose(y, j) for i, j, z in coefficients)
        sign = -sign
        n, a, b, d = height, d, d-rem+r-1, r
    return result
