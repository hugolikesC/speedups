"""Eight nested range sums with analytic answers and no point enumeration."""


def _power(term, exponent):
    result = term
    for _ in range(exponent - 1):
        result = ("*", result, term)
    return result


def _low(n):
    """Sums of the first four positive powers over indices below n."""
    s1 = n * (n - 1) // 2
    s2 = n * (n - 1) * (2*n - 1) // 6
    s3 = s1 * s1
    s4 = n * (n - 1) * (2*n - 1) * (3*n*n - 3*n - 1) // 30
    return s1, s2, s3, s4


def _eighth(n):
    return (10*n**9 - 45*n**8 + 60*n**7 - 42*n**5 + 20*n**3 - 3*n) // 90


def _five_levels(n):
    # At a fixed z, summing 8w for w below 8z gives 256z^2 - 32z.
    # Summing that below 8y+2 yields the cubic in the numerator below.
    # u[r] sums y^r for y from 0 through 8x inclusive, then x below n.
    s1, s2, s3, s4 = _low(n)
    u0 = n + 8*s1
    u1 = (64*s2 + 8*s1) // 2
    u2 = (1024*s3 + 192*s2 + 8*s1) // 6
    u3 = (4096*s4 + 1024*s3 + 64*s2) // 4
    return (131072*u3 + 70656*u2 + 12160*u1 + 672*u0) // 3


def _weighted_chain(n):
    # Three strict inner ranges give (131072x^3-27648x^2+1408x)/3
    # points for fixed x. Weighting by x^6 needs power sums 7, 8 and 9.
    s7 = (3*n**8 - 12*n**7 + 14*n**6 - 7*n**4 + 2*n**2) // 24
    s9 = (2*n**10 - 10*n**9 + 15*n**8 - 14*n**6 + 10*n**4 - 3*n**2) // 20
    return (131072*s9 - 27648*_eighth(n) + 1408*s7) // 3


def _build(a, b, c, d, e, f):
    x, y, z, w, v = (("var", i) for i in range(5))

    deep = ((a,), (1, 8), (2, 0, 8), (0, 0, 0, 8), (0, 0, 0, 0, 8))
    chain = ((d,), (0, 8), (0, 0, 8), (0, 0, 0, 8))

    # Consecutive eighth powers telescope to (8x)^8.
    step = ("-", _power(("+", y, 1), 8), _power(y, 8))

    # At fixed x,y the sum over z is 64(x^2-y^2).
    signed = ("-", ("*", 16, x), ("+", ("*", 2, z), 1))
    s1, s2, s3, _ = _low(c)
    signed_sum = 64 * (8*s3 - (1024*s3 - 192*s2 + 8*s1) // 6)

    # Interchanging x and y negates the value without changing the z range.
    skew = ("*", ("-", x, y), _power(("+", z, 8), 6))

    # The second index can only be zero, making the third range empty.
    hidden = ((f,), (1, 0), (0, 0, 8), (d, 8, 8, 8), (0, 0, 0, 0, 8))

    # On 0..8y, z averages 4y. Only the constant one survives per point.
    residual = ("+", 1, ("*", -1000000, ("-", z, ("*", 4, y))))

    # Only x=1 contributes. Summing 2w+1 gives 64y^2, and summing y-z
    # over z gives 9y-36. Over 0..7 the square and cube sums are 140 and 784.
    mixed = ("*", -1000000, ("*", ("-", y, z), ("+", ("*", 2, w), 1)))
    return (
        ("five-level offsets", deep, 1, _five_levels(a)),
        ("eighth-power steps", ((b,), (0, 8)), step, 8**8 * _eighth(b)),
        ("two-parent stop", ((c,), (0, 8), (0, 8, 8)), signed, signed_sum),
        ("sixth-power chain", chain, _power(x, 6), _weighted_chain(d)),
        ("swapped parents", ((e,), (e, 0), (e, 8, 8)), skew, 0),
        ("hidden empty range", hidden, _power(v, 5), 0),
        ("one-unit residual", ((2,), (1, 8), (1, 0, 8)), residual, 298),
        ("split branches", ((2,), (0, 8), (1, 8, 0), (0, 0, 8, 0)),
         mixed, -1000000 * 64 * (9*784 - 36*140)),
    )


def cases():
    """Return fixed examples at, just below and just above powers of eight."""
    return _build(10**15, 8**14 - 1, 8**15 + 1, 8**16, 8**14, 8**15)
