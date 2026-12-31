"""Exact sums of polynomials over nested nonnegative affine ranges."""


def _origin(expr):
    """The sole point when every range stops at one on the zero prefix."""
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return 0
    op, left, right = expr
    a = _origin(left)
    if op == "*":
        return a * _origin(right) if a else 0
    b = _origin(right)
    return a + b if op == "+" else a - b


def _expand(expr):
    # Digit i of a base-16 key is the exponent of variable i.
    if type(expr) is int:
        return {0: expr} if expr else {}
    if expr[0] == "var":
        return {1 << (4 * expr[1]): 1}
    op, left, right = expr
    a = _expand(left)
    b = _expand(right)
    if op != "*":
        sign = 1 if op == "+" else -1
        for key, value in b.items():
            a[key] = a.get(key, 0) + sign * value
        return a

    if not a or not b:
        return {}
    if len(a) > len(b):
        a, b = b, a
    if len(a) == 1:
        offset, scale = next(iter(a.items()))
        return {key + offset: scale * value for key, value in b.items()}
    result = {}
    for i, x in a.items():
        for j, y in b.items():
            key = i + j
            result[key] = result.get(key, 0) + x * y
    return result


def _moments(stop, degree, stirling):
    """Power sums through the given degree, sharing falling factorials."""
    if degree == 0:
        return (stop,)
    triangle = stop * (stop - 1) // 2
    if degree == 1:
        return stop, triangle
    if degree == 2:
        return stop, triangle, triangle * (2 * stop - 1) // 3
    if degree == 3:
        return stop, triangle, triangle * (2 * stop - 1) // 3, triangle * triangle

    powers = [stop]
    basis = [stop]
    falling = stop
    for k in range(1, degree + 1):
        falling *= stop - k
        basis.append(falling // (k + 1))
        row = stirling[k]
        value = 0
        for j in range(1, k + 1):
            value += row[j] * basis[j]
        powers.append(value)
    return powers


def _pair(poly, n, intercept, slope, stirling):
    """Apply the last two sums directly to moments of the outer index."""
    highest = max(poly) >> 4
    if not slope:
        if not intercept:
            return 0
        x = _moments(n, max(k & 15 for k in poly), stirling)
        y = _moments(intercept, highest, stirling)
        return sum(v * x[k & 15] * y[k >> 4] for k, v in poly.items())

    degree = max((key & 15) + (key >> 4) for key in poly)
    moments = _moments(n, degree + 1, stirling)
    layers = []
    for j in range(highest + 1):
        # Apply the factor (intercept + slope*x - j) to all outer
        # moments. Each row needs one fewer entry than its predecessor.
        c = intercept - j
        if c == 0 and slope == 1:
            moments = moments[1:]
        else:
            moments = [c * a + slope * b for a, b in zip(moments, moments[1:])]
        layers.append(moments)

    total = 0
    for key, value in poly.items():
        a = key & 15
        b = key >> 4
        if b == 0:
            total += value * layers[0][a]
        elif b == 1:
            total += value * (layers[1][a] // 2)
        else:
            weight = 0
            for j in range(1, b + 1):
                weight += stirling[b][j] * (layers[j][a] // (j + 1))
            total += value * weight
    return total


def _affine(poly, intercept, slopes):
    """Multiply by one nonconstant affine factor, collecting overlaps."""
    if not intercept and len(slopes) == 1:
        offset, scale = slopes[0]
        return {k + offset: scale * v for k, v in poly.items() if v}

    result = {k: intercept * v for k, v in poly.items() if v} if intercept else {}
    for offset, scale in slopes:
        for k, v in poly.items():
            dest = k + offset
            result[dest] = result.get(dest, 0) + scale * v
    return result


def _dependent(poly, shift, degree, stop, slopes, stirling):
    if degree == 0:
        return _affine(poly, stop, slopes), 1

    # The sum of x falling j below t is t falling (j+1) divided by j+1.
    # One common denominator pays for all such divisions in this layer.
    denominator = (1, 2, 6, 12, 60, 60, 420, 840, 2520, 2520)[degree]
    mask = (1 << shift) - 1
    columns = [{} for _ in range(degree + 1)]
    for key, value in poly.items():
        if not value:
            continue
        power = key >> shift
        if not power:
            columns[0][key] = value
            continue
        prefix = key & mask
        row = stirling[power]
        for j in range(1, power + 1):
            column = columns[j]
            column[prefix] = column.get(prefix, 0) + value * row[j]

    # Factor the shared products t(t-1)... from the outside in.
    result = {}
    for j in range(degree, -1, -1):
        scale = denominator // (j + 1)
        for key, value in columns[j].items():
            result[key] = result.get(key, 0) + scale * value
        result = _affine(result, stop - j, slopes)
    return result, denominator


def solve(bounds, expr):
    """Sum an integer expression in at most five nested range indices."""
    # While every previous range has only index zero, its slopes vanish.
    for row in bounds:
        if row[0] == 0:
            return 0
        if row[0] > 1:
            break
    else:
        return _origin(expr)

    # Stirling numbers of the second kind, from x**k to falling powers.
    # Degree plus remaining dimension never exceeds ten.
    stirling = (
        (1,),
        (0, 1),
        (0, 1, 1),
        (0, 1, 3, 1),
        (0, 1, 7, 6, 1),
        (0, 1, 15, 25, 10, 1),
        (0, 1, 31, 90, 65, 15, 1),
        (0, 1, 63, 301, 350, 140, 21, 1),
        (0, 1, 127, 966, 1701, 1050, 266, 28, 1),
        (0, 1, 255, 3025, 7770, 6951, 2646, 462, 36, 1),
    )
    poly = _expand(expr)
    denominator = 1
    for i in range(len(bounds) - 1, 1, -1):
        if not poly:
            return 0
        row = bounds[i]
        stop = row[0]
        shift = i * 4
        degree = max(poly) >> shift
        slopes = [(1 << (4 * k), row[k + 1]) for k in range(i) if row[k + 1]]
        if slopes:
            poly, divisor = _dependent(poly, shift, degree, stop, slopes, stirling)
            denominator *= divisor
        elif not stop:
            return 0
        elif not degree:
            poly = {key: stop * value for key, value in poly.items()}
        else:
            sums = _moments(stop, degree, stirling)
            mask = (1 << shift) - 1
            result = {}
            for key, value in poly.items():
                prefix = key & mask
                result[prefix] = result.get(prefix, 0) + value * sums[key >> shift]
            poly = result

    if not poly:
        return 0
    if len(bounds) >= 2:
        return _pair(poly, bounds[0][0], bounds[1][0], bounds[1][1], stirling) // denominator
    sums = _moments(bounds[0][0], max(poly), stirling)
    total = 0
    for power, value in poly.items():
        total += value * sums[power]
    return total // denominator
