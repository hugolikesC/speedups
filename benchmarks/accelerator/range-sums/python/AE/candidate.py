"""Sum integer polynomials over nonnegative affine nested ranges."""

from math import comb


def _rows():
    # Entries (j, a) give the coefficient of n**j in 2520 * sum(t**k
    # for t in range(n)). The largest k with an outer variable is eight.
    return (
        ((1, 2520),),
        ((1, -1260), (2, 1260)),
        ((1, 420), (2, -1260), (3, 840)),
        ((2, 630), (3, -1260), (4, 630)),
        ((1, -84), (3, 840), (4, -1260), (5, 504)),
        ((2, -210), (4, 1050), (5, -1260), (6, 420)),
        ((1, 60), (3, -420), (5, 1260), (6, -1260), (7, 360)),
        ((2, 210), (4, -735), (6, 1470), (7, -1260), (8, 315)),
        ((1, -84), (3, 560), (5, -1176), (7, 1680), (8, -1260), (9, 280)),
    )


def _moments(n, degree):
    """Exact sums at an integer stop, factored using n(n-1)."""
    if degree == 0:
        return (n,)
    u = n * (n - 1)
    a = u // 2
    if degree == 1:
        return n, a
    b = u * (2 * n - 1) // 6
    if degree == 2:
        return n, a, b
    c = a * a
    if degree == 3:
        return n, a, b, c
    d = b * (3 * u - 1) // 5
    if degree == 4:
        return n, a, b, c, d
    e = c * (2 * u - 1) // 3
    if degree == 5:
        return n, a, b, c, d, e
    f = b * ((3 * u - 3) * u + 1) // 7
    if degree == 6:
        return n, a, b, c, d, e, f
    g = c * ((3 * u - 4) * u + 2) // 6
    if degree == 7:
        return n, a, b, c, d, e, f, g
    h = b * (((5 * u - 10) * u + 9) * u - 3) // 15
    if degree == 8:
        return n, a, b, c, d, e, f, g, h
    i = c * (((2 * u - 5) * u + 6) * u - 3) // 5
    return n, a, b, c, d, e, f, g, h, i


def _expand(expr, indices):
    if type(expr) is int:
        return {0: expr} if expr else {}
    if expr[0] == "var":
        bit = indices[expr[1]]
        return {bit: 1} if bit else {}

    op, x, y = expr
    left = _expand(x, indices)
    if op == "*" and not left:
        return {}
    right = _expand(y, indices)
    if op != "*":
        sign = 1 if op == "+" else -1
        for k, b in right.items():
            c = left.get(k, 0) + sign * b
            if c:
                left[k] = c
            else:
                del left[k]
        return left

    # Exponents occupy four bits each. Degree never exceeds ten,
    # so adding two packed keys multiplies monomials without carry.
    if len(left) == 1 or len(right) == 1:
        return {i + j: a * b for i, a in left.items() for j, b in right.items()}
    result = {}
    for i, a in left.items():
        for j, b in right.items():
            k = i + j
            result[k] = result.get(k, 0) + a * b
    return {k: v for k, v in result.items() if v}


def _unit(poly, shift, bit, offset):
    """Use the power sum to x, then include x and x+1 if needed."""
    rows = _rows()
    result = {}
    mask = (1 << shift) - 1
    for key, c in poly.items():
        e, rest = key >> shift, key & mask
        for j, weight in rows[e]:
            k = rest + j * bit
            result[k] = result.get(k, 0) + c * weight
        if offset:
            scaled = c * 2520
            k = rest + e * bit
            result[k] = result.get(k, 0) + scaled
            if offset == 2:
                for j in range(e + 1):
                    k = rest + j * bit
                    result[k] = result.get(k, 0) + scaled * comb(e, j)
    return result


def _multiply_add(poly, constant, slopes, base):
    """Add poly times one affine stop to a disjoint coefficient dictionary."""
    for key, c in poly.items():
        if c:
            if constant:
                base[key] = base.get(key, 0) + constant * c
            for bit, slope in slopes:
                k = key + bit
                base[k] = base.get(k, 0) + slope * c
    return base


def _affine(poly, shift, degree, constant, slopes):
    # Collect like powers of the same stop across all summands. Horner's
    # rule then needs only multiplication by a single affine polynomial.
    rows = _rows()
    terms = [{} for _ in range(degree + 2)]
    mask = (1 << shift) - 1
    for key, c in poly.items():
        rest = key & mask
        for j, weight in rows[key >> shift]:
            part = terms[j]
            part[rest] = part.get(rest, 0) + c * weight
    result = terms.pop()
    while terms:
        result = _multiply_add(result, constant, slopes, terms.pop())
    return result


def solve(bounds, expr):
    """Return the exact sum, with no loops proportional to any stop."""
    if not expr or not bounds[0][0]:
        return 0

    # Remove singleton axes before expansion. Their only possible index
    # is zero, so later bounds may themselves become constant.
    indices, axes = [], []
    for row in bounds:
        n = row[0]
        slopes = [(bit, a) for bit, a in zip(indices, row[1:]) if bit and a] if indices else ()
        if not slopes:
            if n == 0:
                return 0
            if n == 1:
                indices.append(0)
                continue
        indices.append(1 << (4 * len(axes)))
        axes.append((n, slopes))

    poly = _expand(expr, indices)
    if not axes:
        return poly.get(0, 0)
    factor = divisor = 1
    for i in range(len(axes) - 1, 0, -1):
        if not poly:
            return 0
        n, slopes = axes[i]
        shift = 4 * i
        degree = max(poly) >> shift
        if not slopes:
            if degree == 0:
                # This unused independent axis only scales the final result.
                factor *= n
                continue
            moments = _moments(n, degree)
            mask = (1 << shift) - 1
            result = {}
            for key, c in poly.items():
                rest = key & mask
                result[rest] = result.get(rest, 0) + c * moments[key >> shift]
        elif degree == 0:
            result = _multiply_add(poly, n, slopes, {})
        else:
            if len(slopes) == 1 and slopes[0][1] == 1 and n <= 2:
                result = _unit(poly, shift, slopes[0][0], n)
            else:
                result = _affine(poly, shift, degree, n, slopes)
            divisor *= 2520
        poly = {k: v for k, v in result.items() if v}

    if not poly:
        return 0
    n = axes[0][0]
    degree = max(poly)
    if degree == 0:
        return factor * n * poly[0] // divisor
    moments = _moments(n, degree)
    return factor * sum(c * moments[k] for k, c in poly.items()) // divisor
