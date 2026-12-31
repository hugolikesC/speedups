"""Exact nested range sums by eliminating one polynomial variable at a time."""

from math import comb


def _expand(expr):
    # Four bits per exponent. Total degree is at most ten, so adding
    # monomial codes cannot carry from one variable into another.
    if type(expr) is int:
        return {0: expr} if expr else {}
    op = expr[0]
    if op == "var":
        return {1 << (4 * expr[1]): 1}

    left = _expand(expr[1])
    if op == "*" and not left:
        return {}
    right = _expand(expr[2])
    if op == "*":
        if len(left) > len(right):
            left, right = right, left
        if not left:
            return {}
        if len(left) == 1:
            key, value = left.popitem()
            return {term + key: weight * value for term, weight in right.items()}
        result = {}
        for i, a in left.items():
            for j, b in right.items():
                key = i + j
                result[key] = result.get(key, 0) + a * b
        return {k: v for k, v in result.items() if v}

    sign = 1 if op == "+" else -1
    for key, value in right.items():
        updated = left.get(key, 0) + sign * value
        if updated:
            left[key] = updated
        else:
            left.pop(key, None)
    return left


def _series():
    # S_p(n) = sum(j**p for j in range(n)). Each row supplies a divisor
    # and the numerator coefficients of n, n**2, ... through n**(p+1).
    # Telescoping (j+1)**(p+1) - j**(p+1) determines these rows.
    return (
        (1, (1,)),
        (2, (-1, 1)),
        (6, (1, -3, 2)),
        (4, (0, 1, -2, 1)),
        (30, (-1, 0, 10, -15, 6)),
        (12, (0, -1, 0, 5, -6, 2)),
        (42, (1, 0, -7, 0, 21, -21, 6)),
        (24, (0, 2, 0, -7, 0, 14, -12, 3)),
        (90, (-3, 0, 20, 0, -42, 0, 60, -45, 10)),
    )


def _moments(n, degree):
    if degree == 0:
        return (n,)
    u = n * (n - 1)
    first = u // 2
    if degree == 1:
        return n, first
    second = first * (2 * n - 1) // 3
    if degree == 2:
        return n, first, second
    third = first * first
    moments = [n, first, second, third]
    # Factor the same power sums in u so the even powers share S_2
    # and the higher odd powers share S_3.
    if degree >= 4:
        moments.append(second * (3 * u - 1) // 5)
    if degree >= 5:
        moments.append(third * (2 * u - 1) // 3)
    if degree >= 6:
        square = u * u
        moments.append(second * (3 * square - 3 * u + 1) // 7)
    if degree >= 7:
        moments.append(third * (3 * square - 4 * u + 2) // 6)
    if degree >= 8:
        cube = square * u
        moments.append(second * (5 * cube - 10 * square + 9 * u - 3) // 15)
    if degree == 9:
        moments.append(third * (2 * cube - 5 * square + 6 * u - 3) // 5)
    return moments


def _pair(poly, n, extra):
    # Project x**a S_p(x) straight onto the moments of x. The optional
    # final entries of the inner range add x**p and then (x+1)**p.
    degree = max((k & 15) + (k >> 4) for k in poly) + 1
    moments = _moments(n, degree)
    series = _series()
    total = 0
    for key, weight in poly.items():
        a = key & 15
        p = key >> 4
        if p == 0:
            value = moments[a + 1] + extra * moments[a]
        elif p == 1:
            value = (moments[a + 2] + (2 * extra - 1) * moments[a + 1]) // 2
            if extra == 2:
                value += moments[a]
        else:
            divisor, coefficients = series[p]
            value = 0
            for j, c in enumerate(coefficients, 1):
                if c:
                    value += c * moments[a + j]
            value //= divisor
            if extra:
                value += moments[a + p]
            if extra == 2:
                for j in range(p + 1):
                    value += comb(p, j) * moments[a + j]
        total += weight * value
    return total


def _fixed(poly, shift, n, degree):
    mask = (1 << shift) - 1
    if n == 1:
        return {k: v for k, v in poly.items() if k <= mask}
    sums = _moments(n, degree)
    reduced = {}
    for key, weight in poly.items():
        prefix = key & mask
        reduced[prefix] = reduced.get(prefix, 0) + weight * sums[key >> shift]
    return {k: v for k, v in reduced.items() if v}


def _unit(poly, shift, variable, extra, scale):
    # S_p(x+1) = S_p(x) + x**p, including p=0. No polynomial
    # multiplication is needed when the stop is just x or x+1.
    series = _series()
    mask = (1 << shift) - 1
    result = {}
    for key, value in poly.items():
        p = key >> shift
        prefix = key & mask
        if extra:
            target = prefix + p * variable
            result[target] = result.get(target, 0) + scale * value
        divisor, coefficients = series[p]
        weight = (scale // divisor) * value
        for coefficient in coefficients:
            prefix += variable
            if coefficient:
                result[prefix] = result.get(prefix, 0) + coefficient * weight
    return {k: v for k, v in result.items() if v}


def _affine(poly, shift, factors, degree, scale):
    # Combine powers of the same stop before substituting its affine form.
    # Each bucket is a polynomial in earlier positions only.
    series = _series()
    mask = (1 << shift) - 1
    buckets = [{} for _ in range(degree + 1)]
    if degree:
        buckets.append({})
        for key, value in poly.items():
            divisor, coefficients = series[key >> shift]
            prefix = key & mask
            weight = value * (scale // divisor)
            for j, coefficient in enumerate(coefficients, 1):
                if coefficient:
                    group = buckets[j]
                    group[prefix] = group.get(prefix, 0) + weight * coefficient
        current = buckets.pop()
    else:
        current = poly
    while buckets:
        target = buckets.pop()
        for key, value in current.items():
            if value:
                for term, coeff in factors:
                    new = key + term
                    target[new] = target.get(new, 0) + value * coeff
        current = target
    return {k: v for k, v in current.items() if v}


def solve(bounds, expr):
    """Return the scalar sum for nested nonnegative affine ranges."""
    outer = bounds[0][0]
    if not outer or expr == 0:
        return 0
    if len(bounds) == 1:
        if type(expr) is int:
            return outer * expr
        if expr[0] == "var":
            return outer * (outer - 1) // 2

    poly = _expand(expr)
    multiplier = denominator = 1
    for i in range(len(bounds) - 1, 0, -1):
        if not poly:
            return 0
        row = bounds[i]
        if i == 1 and row[1] == 1 and row[0] <= 2:
            return _pair(poly, outer, row[0]) * multiplier // denominator
        shift = 4 * i
        degree = max(poly) >> shift
        slopes = sum(row[1:])
        if not slopes:
            if not row[0]:
                return 0
            if not degree:
                multiplier *= row[0]
            else:
                poly = _fixed(poly, shift, row[0], degree)
            continue

        # Least common multiple of the power sum divisors through degree.
        # An inner elimination always leaves at least one outer variable.
        scale = (1, 2, 6, 12, 60, 60, 420, 840, 2520)[degree]
        denominator *= scale
        if row[0] <= 1 and slopes == 1:
            variable = 1 << (4 * (row.index(1, 1) - 1))
            poly = _unit(poly, shift, variable, row[0], scale)
        else:
            factors = [(1 << (4 * j), c) for j, c in enumerate(row[1:]) if c]
            if row[0]:
                factors.append((0, row[0]))
            poly = _affine(poly, shift, factors, degree, scale)

    if outer == 1 or not poly:
        total = poly.get(0, 0)
    else:
        moments = _moments(outer, max(poly))
        total = sum(weight * moments[power] for power, weight in poly.items())
    # The numerator is a scaled sum of integer contributions.
    return total * multiplier // denominator
