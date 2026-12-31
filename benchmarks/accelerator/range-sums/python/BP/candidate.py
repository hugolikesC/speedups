"""Exact nested polynomial sums with sparse, integer-scaled antidifferences."""


def _sums():
    # Row r holds (power, coefficient) pairs for 2520 * sum(x**r, x < n).
    # Each polynomial vanishes at zero. Its forward difference is 2520*n**r.
    return (
        ((1, 2520),),
        ((2, 1260), (1, -1260)),
        ((3, 840), (2, -1260), (1, 420)),
        ((4, 630), (3, -1260), (2, 630)),
        ((5, 504), (4, -1260), (3, 840), (1, -84)),
        ((6, 420), (5, -1260), (4, 1050), (2, -210)),
        ((7, 360), (6, -1260), (5, 1260), (3, -420), (1, 60)),
        ((8, 315), (7, -1260), (6, 1470), (4, -735), (2, 210)),
        ((9, 280), (8, -1260), (7, 1680), (5, -1176), (3, 560), (1, -84)),
        ((10, 252), (9, -1260), (8, 1890), (6, -1764), (4, 1260), (2, -378)),
    )


def _moments(n, degree):
    """Unscaled sums for a numeric stop. Factor the common low powers."""
    if not degree:
        return (n,)
    span = n * (n - 1)
    triangle = span // 2
    if degree == 1:
        return n, triangle
    squares = triangle * (2 * n - 1) // 3
    if degree == 2:
        return n, triangle, squares
    cubes = triangle * triangle
    if degree == 3:
        return n, triangle, squares, cubes
    # The same power-sum polynomials factor into even and odd families.
    values = [n, triangle, squares, cubes, squares * (3 * span - 1) // 5]
    if degree >= 5:
        values.append(cubes * (2 * span - 1) // 3)
    if degree >= 6:
        values.append(squares * ((3 * span - 3) * span + 1) // 7)
    if degree >= 7:
        values.append(cubes * ((3 * span - 4) * span + 2) // 6)
    if degree >= 8:
        values.append(squares * (((5 * span - 10) * span + 9) * span - 3) // 15)
    if degree == 9:
        values.append(cubes * (((2 * span - 5) * span + 6) * span - 3) // 5)
    return values


def _triangle(poly, n, extra):
    """Contract the final two indices directly when y stops at x + extra."""
    rows = _sums()
    degree = max((key & 15) + (key >> 4) for key in poly)
    moments = _moments(n, degree + 1)
    total = 0
    for key, value in poly.items():
        a, b = key & 15, key >> 4
        weight = 0
        for j, w in rows[b]:
            weight += w * moments[a + j]
        if extra:
            weight += 2520 * moments[a + b]
            if extra == 2:
                # The other extra point contributes x**a * (x+1)**b.
                coefficient = 2520
                for j in range(b + 1):
                    weight += coefficient * moments[a + j]
                    coefficient = coefficient * (b - j) // (j + 1)
        total += value * weight
    return total // 2520


def _merge(poly, key, value):
    value += poly.get(key, 0)
    if value:
        poly[key] = value
    else:
        poly.pop(key, None)


def _origin(expr):
    """A chain of unit stops visits the origin exactly once."""
    if type(expr) is int:
        return expr
    op = expr[0]
    if op == "var":
        return 0
    a = _origin(expr[1])
    if op == "*":
        return a * _origin(expr[2]) if a else 0
    b = _origin(expr[2])
    return a + b if op == "+" else a - b


def _expand(expr, first):
    # Four bits per exponent suffice through degree ten. The first remaining
    # index occupies the lowest four bits, so the innermost power is on top.
    if type(expr) is int:
        return {0: expr} if expr else {}
    op = expr[0]
    if op == "var":
        pos = expr[1] - first
        return {} if pos < 0 else {1 << (4 * pos): 1}
    left = _expand(expr[1], first)
    if op == "*" and not left:
        return {}
    right = _expand(expr[2], first)
    if op == "*":
        if len(left) == len(right) == 1:
            a, x = left.popitem()
            b, y = right.popitem()
            return {a + b: x * y}
        result = {}
        for a, x in left.items():
            for b, y in right.items():
                _merge(result, a + b, x * y)
        return result
    for k, v in right.items():
        _merge(left, k, v if op == "+" else -v)
    return left


def _linear_into(out, poly, base, slopes):
    """Accumulate an affine multiple using shifts of packed monomial keys."""
    for key, value in poly.items():
        if not value:
            continue
        if base:
            out[key] = out.get(key, 0) + value * base
        for delta, factor in slopes:
            dest = key + delta
            out[dest] = out.get(dest, 0) + value * factor
    return out


def _dependent(poly, shift, degree, base, slopes):
    rows = _sums()
    mask = (1 << shift) - 1
    if len(slopes) == 1 and slopes[0][1] == 1 and base <= 1:
        # At stop y, summing x**r simply shifts powers of y. Stop y+1
        # includes exactly one more point, contributing y**r.
        delta = slopes[0][0]
        out = {}
        for key, value in poly.items():
            head, power = key & mask, key >> shift
            for j, w in rows[power]:
                dest = head + j * delta
                out[dest] = out.get(dest, 0) + value * w
            if base:
                dest = head + power * delta
                out[dest] = out.get(dest, 0) + 2520 * value
        return out

    # Group coefficients by power of the stop. Horner substitution needs
    # just one multiplication by the affine stop at each level.
    levels = [{} for _ in range(degree + 2)]
    for key, value in poly.items():
        head = key & mask
        for j, w in rows[key >> shift]:
            level = levels[j]
            level[head] = level.get(head, 0) + value * w
    out = levels.pop()
    while levels:
        out = _linear_into(levels.pop(), out, base, slopes)
    return out


def solve(bounds, expr):
    """Sum over all valid positions without enumerating the iteration space."""
    d = len(bounds)
    first = 0
    # A leading run of unit stops fixes every such position to zero.
    while first < d and bounds[first][0] == 1:
        first += 1
    if first == d:
        return _origin(expr)
    if not bounds[first][0]:
        return 0
    poly = _expand(expr, first)
    if not poly:
        return 0

    scale = multiplier = 1
    for i in range(d - 1, first, -1):
        row = bounds[i]
        base = row[0]
        if i == first + 1 and base <= 2 and row[i] == 1:
            return _triangle(poly, bounds[first][0], base) * multiplier // scale
        slopes = [(1 << (4 * k), a) for k, a in enumerate(row[first + 1:]) if a]
        shift = 4 * (i - first)
        degree = max(poly) >> shift
        if not slopes:
            if not base:
                return 0
            if not degree:
                multiplier *= base
                continue
            moments = _moments(base, degree)
            mask = (1 << shift) - 1
            result = {}
            for key, value in poly.items():
                _merge(result, key & mask, value * moments[key >> shift])
            poly = result
        else:
            if degree:
                poly = _dependent(poly, shift, degree, base, slopes)
                scale *= 2520
            else:
                poly = _linear_into({}, poly, base, slopes)
            poly = {key: value for key, value in poly.items() if value}
        if not poly:
            return 0

    if len(poly) == 1:
        key, value = poly.popitem()
        return value * _moments(bounds[first][0], key)[key] * multiplier // scale
    moments = _moments(bounds[first][0], max(poly))
    total = sum(value * moments[key] for key, value in poly.items())
    return total * multiplier // scale
