"""Five nested ranges with degree-five integer summands."""

from math import comb


def _product(first, *others):
    for factor in others:
        first = ("*", first, factor)
    return first


def _roof_total(n):
    # Four independent indices below i give two equal squared-gap sums.
    # Summing (j-k)**2 over all ordered pairs gives i**2 * (i**2 - 1) / 6.
    # Telescope (x+1)**r - x**r to get each power sum over 0 <= x < n.
    sums = [n]
    for p in range(1, 10):
        lower = sum(comb(p + 1, j) * sums[j] for j in range(p))
        sums.append((n ** (p + 1) - lower) // (p + 1))
    return (2 * sums[9] + sums[8] - 4 * sums[7] - 2 * sums[6]
            + 2 * sums[5] + sums[4]) // 36


def _tail_total(n):
    # Swap i and j. Their shared range of m cancels, leaving at most 12
    # terms for each pair of middle indices, even at the largest n.
    result = 0
    for i in range(1, 3):
        for j in range(i):
            for k in range(i + j):
                for l in range(2 + k):
                    start = n + 8 * j + 2 * i + l
                    stop = n + 8 * i + 2 * j + l
                    tail = sum(m * m for m in range(start, stop))
                    result -= 1000000 * (i - j) * (k + 1) * (l + 1) * tail
    return result


def cases():
    i, j, k, l, m = (("var", index) for index in range(5))
    examples = []

    # Choose five distinct positions in descending order. The six gaps
    # are nonnegative and sum to n-5. Marking r objects across specified
    # gaps gives C(n,5+r) configurations. Use m**2 = 2*C(m,2) + C(m,1).
    n = 10**15
    bounds = ((n,), (0, 1), (0, 0, 1), (0, 0, 0, 1), (0, 0, 0, 0, 1))
    expr = _product(m, m, ("-", ("-", l, m), 1), ("-", ("-", j, k), 1),
                    ("-", ("-", i, j), 1))
    examples.append(("marked gaps", bounds, expr, 2 * comb(n, 10) + comb(n, 9)))

    n = 10**12 + 137
    bounds = ((n,), (0, 1), (0, 1, 0), (0, 1, 0, 0), (0, 1, 0, 0, 0))
    a, b = ("-", j, k), ("-", l, m)
    expr = _product(a, a, b, b, ("+", ("*", 2, i), 1))
    examples.append(("shared roof", bounds, expr, _roof_total(n)))

    # Only k=1 contributes. Summing (m-1)**2 from m=0 to 8 gives 141.
    # The l squares give 2*C(j+1,3)+C(j+1,2). The i-j weights sum to
    # C(n-j,2). Summing the products over j splits a subset at one member.
    n = 10**13 + 9
    bounds = ((n,), (0, 1), (2, 0, 0), (0, 0, 1, 1), (1, 0, 0, 8, 0))
    expr = _product(("-", i, j), l, l, ("-", m, k), ("-", m, k))
    total = 141 * (2 * comb(n + 2, 6) + comb(n + 2, 5))
    examples.append(("binary branch", bounds, expr, total))

    n = 10**15 - 1
    bounds = ((3,), (3, 0), (0, 1, 1), (2, 0, 0, 1), (n, 8, 2, 0, 1))
    expr = _product(-1000000, ("-", i, j), ("+", k, 1), ("+", l, 1), m, m)
    examples.append(("opposite tails", bounds, expr, _tail_total(n)))

    # The inner linear factor sums to 2+i+l. Reflecting a triangular
    # pair exchanges its high and low positions about the midpoint.
    # Thus the weighted mean of i+l is n-1 across the two triangles.
    n = 10**14 + 39
    bounds = ((n,), (0, 1), (n, 0, 0), (0, 0, 0, 1), (2, 1, 0, 0, 1))
    a, b = ("-", i, j), ("-", k, l)
    expr = _product(a, a, b, b, ("-", ("-", ("*", 2, m), i), l))
    triangle = n * n * (n * n - 1) // 12
    examples.append(("coupled triangles", bounds, expr, (n + 1) * triangle**2))

    # The last two loops sum squared gaps to T(x) = (x**4-x**2)/12.
    # The signed cube takes differences of T with strides 2, 4 and 8.
    # Only the quartic survives, giving 2*2*4*8 times the center n+7.
    n = 10**15 - 3
    bounds = ((2,), (2, 0), (2, 0, 0), (n, 2, 4, 8), (0, 0, 0, 0, 1))
    signs = tuple(("-", ("*", 2, v), 1) for v in (i, j, k))
    expr = _product(*signs, ("-", l, m), ("-", l, m))
    examples.append(("shifted quartic", bounds, expr, 128 * (n + 7)))

    # k can only be zero, so l never has a first iteration.
    n = 2 * 10**14 + 3
    bounds = ((n,), (0, 8), (1, 0, 0), (0, 0, 0, 8), (n, 3, 2, 1, 4))
    a, b = ("+", i, j), ("+", m, 1)
    expr = _product(a, a, ("-", ("+", k, 1), l), b, b)
    examples.append(("empty fourth range", bounds, expr, 0))

    # All 63 syntax nodes are used. Group binary vectors by their sum.
    bounds = ((2,), (2, 0), (2, 0, 0), (2, 0, 0, 0), (2, 0, 0, 0, 0))
    base = 1
    for v in (i, j, k, l, m):
        base = ("+", base, v)
    expr = ("+", 1000000, _product(-1000000, base, base, base, base, base))
    total = 1000000 * sum(comb(5, r) * (1 - (1 + r)**5) for r in range(6))
    examples.append(("dense binary cube", bounds, expr, total))

    return tuple(examples)
