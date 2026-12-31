"""Repeated factors in nested loops, with independently derived totals."""

from math import comb


def _power(factor, count):
    # The input language has multiplication but no exponentiation operator.
    tree = factor
    for _ in range(1, count):
        tree = ("*", tree, factor)
    return tree


def _sums(n, degree):
    """Return sums of consecutive powers on the half-open interval [0, n)."""
    totals = [n]
    for p in range(1, degree + 1):
        # Telescope (j+1)^(p+1) - j^(p+1) and isolate the term in j^p.
        lower = sum(comb(p + 1, k) * totals[k] for k in range(p))
        totals.append((n ** (p + 1) - lower) // (p + 1))
    return totals


def cases():
    x, y, z, w, v = (("var", i) for i in range(5))
    out = []

    # Nine factors followed by fifteen signed scalings reach depth 24.
    n = 10**15
    scaled = _power(x, 9)
    for _ in range(15):
        scaled = ("*", scaled, -1000000)
    out.append(("deep signed ninth", ((n,),), scaled,
                (-1000000)**15 * _sums(n, 9)[9]))

    # For y <= x, the positive span j = x-y+1 occurs n+1-j times.
    n = 10**12 + 37
    s = _sums(n + 1, 9)
    span = ("+", ("-", x, y), 1)
    out.append(("inclusive span eighth", ((n,), (1, 1)),
                _power(span, 8), (n + 1) * s[8] - s[9]))

    # Centering 0 <= y < 8x leaves -4x as the sole unpaired endpoint.
    # The x = 0 slice is empty and contributes zero to the formula too.
    n = 10**15 - 1
    centered = ("-", y, ("*", 4, x))
    out.append(("missing mirror", ((n,), (0, 8)),
                ("*", x, _power(centered, 7)), -(4**7) * _sums(n, 8)[8]))

    # A fixed z admits C(n-1-z, 2) choices of y and x above it.
    n = 10**13 + 19
    s = _sums(n, 9)
    total = ((n - 1) * (n - 2) * s[7] - (2 * n - 3) * s[8] + s[9]) // 2
    out.append(("innermost seventh", ((n,), (0, 1), (0, 0, 1)),
                _power(z, 7), total))

    # Given j = x-y, the remaining indices satisfy w <= z <= y < n-j.
    # Expand C(n-j+2, 3) to count these weakly ordered triples.
    n = 10**14 + 61
    s = _sums(n, 9)
    total = (
        n * (n + 1) * (n + 2) * s[6]
        - (3 * n * n + 6 * n + 2) * s[7]
        + (3 * n + 3) * s[8] - s[9]
    ) // 6
    out.append(("staircase gap sixth", ((n,), (1, 1), (1, 0, 1), (1, 0, 0, 1)),
                _power(("-", x, y), 6), total))

    # For q = x+y+z there are q*(1+2*x)+q*(q-1)/2 choices of w and v.
    # The six values of y+z sum to 9 and their squares sum to 19.
    n = 10**12 + 401
    s = _sums(n, 7)
    bounds = ((n,), (2, 0), (3, 0, 0), (0, 1, 1, 1), (1, 2, 0, 0, 1))
    out.append(("four unused indices", bounds, _power(x, 5),
                15 * s[7] + 30 * s[6] + 14 * s[5]))

    # The singleton second range forces y to zero. No third position
    # exists, even though both later ranges have positive constants.
    n = 10**15
    bounds = ((n,), (1, 0), (0, 0, 8), (7, 8, 8, 8), (n, 8, 8, 8, 8))
    out.append(("unreachable fifth", bounds, _power(("-", v, w), 5), 0))

    # The second term is antisymmetric on a square. The first counts
    # each positive distance j in both directions, n-j times each.
    n = 13
    left = _power(("-", x, y), 8)
    right = ("*", _power(("-", y, x), 7), ("+", y, x))
    total = 2 * sum((n - j) * j**8 for j in range(1, n))
    out.append(("paired opposite signs", ((n,), (n, 0)), ("-", left, right), total))
    return tuple(out)
