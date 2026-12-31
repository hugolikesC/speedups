"""Exact summation by eliminating one range variable at a time."""


def _series(power):
    # Numerator coefficients of n, n^2, ... and a positive denominator.
    # The polynomial vanishes at 0 and has forward difference n**power.
    return (
        ((1,), 1),
        ((-1, 1), 2),
        ((1, -3, 2), 6),
        ((0, 1, -2, 1), 4),
        ((-1, 0, 10, -15, 6), 30),
        ((0, -1, 0, 5, -6, 2), 12),
        ((1, 0, -7, 0, 21, -21, 6), 42),
        ((0, 2, 0, -7, 0, 14, -12, 3), 24),
        ((-3, 0, 20, 0, -42, 0, 60, -45, 10), 90),
        ((0, -3, 0, 10, 0, -14, 0, 15, -10, 2), 20),
    )[power]


def _moment(n, power):
    if not power:
        return n
    if power == 1:
        return n * (n - 1) // 2
    if power == 2:
        return n * (n - 1) * (2 * n - 1) // 6
    if power == 3:
        return (n * (n - 1) // 2) ** 2
    coefficients, divisor = _series(power)
    value = 0
    for c in reversed(coefficients):
        value = (value + c) * n
    return value // divisor


def _expand(expr):
    # Four bits per exponent suffice even after the degree increases
    # through summation. Multiplying monomials just adds their keys.
    if type(expr) is int:
        return {0: expr} if expr else {}
    if expr[0] == "var":
        return {1 << (4 * expr[1]): 1}
    op, a, b = expr
    if op == "-" and a == b:
        return {}
    left = _expand(a)
    if op == "*":
        if not left:
            return left
        right = left if a == b else _expand(b)
        if not right:
            return right
        if len(left) == len(right) == 1:
            i, x = next(iter(left.items()))
            j, y = next(iter(right.items()))
            return {i + j: x * y}
        out = {}
        for i, x in left.items():
            for j, y in right.items():
                k = i + j
                z = out.get(k, 0) + x * y
                if z:
                    out[k] = z
                else:
                    out.pop(k, None)
        return out
    for k, y in _expand(b).items():
        z = left.get(k, 0) + (y if op == "+" else -y)
        if z:
            left[k] = z
        else:
            left.pop(k, None)
    return left


def _fixed(poly, shift, stop):
    # Reuse moments only inside this one elimination.
    mask = (1 << shift) - 1
    if stop == 1:
        return {key: c for key, c in poly.items() if key <= mask}
    sums = {0: stop}
    out = {}
    for key, c in poly.items():
        exponent = key >> shift
        if exponent not in sums:
            sums[exponent] = _moment(stop, exponent)
        base = key & mask
        out[base] = out.get(base, 0) + c * sums[exponent]
    return {key: c for key, c in out.items() if c}


def _linear(poly, constant, factors, out):
    """Add the product of poly and a linear form into a fresh destination."""
    for key, c in poly.items():
        if constant:
            out[key] = out.get(key, 0) + c * constant
        for unit, weight in factors:
            target = key + unit
            out[target] = out.get(target, 0) + c * weight
    return {key: c for key, c in out.items() if c}


def _dependent(poly, shift, constant, factors, degree):
    if not degree:
        return _linear(poly, constant, factors, {}), 1
    # Least common multiple of the denominators up to this degree.
    scale = (1, 2, 6, 12, 60, 60, 420, 840, 2520, 2520)[degree]
    mask = (1 << shift) - 1

    if len(factors) == 1 and factors[0][1] == 1 and constant <= 2:
        # S_r(x+1) adds x**r to S_r(x). One more endpoint adds (x+1)**r.
        unit = factors[0][0]
        out = {}
        for key, c in poly.items():
            base = key & mask
            exponent = key >> shift
            if constant:
                target = base + exponent * unit
                out[target] = out.get(target, 0) + scale * c
            if constant == 2:
                target = base
                term = scale * c
                out[target] = out.get(target, 0) + term
                for j in range(1, exponent + 1):
                    target += unit
                    term = term * (exponent + 1 - j) // j
                    out[target] = out.get(target, 0) + term
            coefficients, divisor = _series(exponent)
            weight = c * (scale // divisor)
            for factor in coefficients:
                base += unit
                if factor:
                    out[base] = out.get(base, 0) + weight * factor
        return {key: c for key, c in out.items() if c}, scale

    # Collect the coefficients of each power of the stop before substitution.
    # Horner evaluation then needs only multiplication by a linear form.
    groups = [{} for _ in range(degree + 2)]
    for key, c in poly.items():
        base = key & mask
        coefficients, divisor = _series(key >> shift)
        weight = c * (scale // divisor)
        for j, factor in enumerate(coefficients, 1):
            if factor:
                group = groups[j]
                group[base] = group.get(base, 0) + factor * weight
    result = groups[-1]
    for j in range(degree, -1, -1):
        result = _linear(result, constant, factors, groups[j])
    return result, scale


def _origin(expr):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return 0
    op, a, b = expr
    left = _origin(a)
    if op == "*":
        return left * _origin(b) if left else 0
    return left + _origin(b) if op == "+" else left - _origin(b)


def _pair(poly, n, offset, slope):
    # L = offset + slope*x. Sum L and x*L across the outer range.
    first = n * (n - 1) // 2
    count = n * offset + slope * first
    result = poly.get(0, 0) * count
    if 1 in poly or 16 in poly:
        outer = offset * first + slope * (first * (2 * n - 1) // 3)
        # The inner index contributes L*(L-1)/2 on each outer iteration.
        inner = ((offset - 1) * count + slope * outer) // 2
        result += poly.get(1, 0) * outer + poly.get(16, 0) * inner
    return result


def solve(bounds, expr):
    n = bounds[0][0]
    if not n:
        return 0
    if len(bounds) == 1:
        if type(expr) is int:
            return n * expr
        if expr[0] == "var":
            return n * (n - 1) // 2

    if n == 1:
        # Until a range has two choices the only reachable prefix is zero.
        for row in bounds[1:]:
            if not row[0]:
                return 0
            if row[0] > 1:
                break
        else:
            return _origin(expr)

    poly = _expand(expr)
    multiplier = divisor = 1
    for i in range(len(bounds) - 1, 0, -1):
        if not poly:
            return 0
        row = bounds[i]
        stop = row[0]
        if i == 1 and poly.keys() <= {0, 1, 16}:
            return _pair(poly, n, stop, row[1]) * multiplier // divisor
        shift = 4 * i
        degree = max(poly) >> shift
        factors = [(1 << (4 * j), c) for j, c in enumerate(row[1:]) if c]
        if not factors:
            if not stop:
                return 0
            if degree:
                poly = _fixed(poly, shift, stop)
            else:
                multiplier *= stop
        else:
            poly, scale = _dependent(poly, shift, stop, factors, degree)
            divisor *= scale

    total = 0
    for power, c in poly.items():
        total += c * _moment(n, power)
    return total * multiplier // divisor
