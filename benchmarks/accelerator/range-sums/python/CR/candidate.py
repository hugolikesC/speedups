"""Exact summation of polynomials on nested nonnegative affine ranges."""


def _basis():
    # Sum of x**p over 0 <= x < t, for p = 0,...,9. Each entry gives
    # a denominator and the numerators for t, t**2, ... in ascending order.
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
        (20, (0, -3, 0, 10, 0, -14, 0, 15, -10, 2)),
    )


def _constant(power, stop, basis):
    if power == 0:
        return stop
    if power == 1:
        return stop * (stop - 1) // 2
    if power == 2:
        return stop * (stop - 1) * (2 * stop - 1) // 6
    denominator, coefficients = basis[power]
    total = 0
    for c in reversed(coefficients):
        total = total * stop + c
    return total * stop // denominator


def _origin(expr):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return 0
    op, x, y = expr
    a, b = _origin(x), _origin(y)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    return a * b


def _expand(expr):
    # Four bits per exponent. Total degree never exceeds ten.
    if type(expr) is int:
        return {0: expr} if expr else {}
    if expr[0] == "var":
        return {1 << (4 * expr[1]): 1}
    op, a, b = expr
    if op == "-" and a == b:
        return {}
    left = _expand(a)
    if op == "*" and not left:
        return {}
    right = _expand(b)
    if op == "*":
        if not right:
            return {}
        if len(right) < len(left):
            left, right = right, left
        if len(left) == 1:
            (key, scale), = left.items()
            return {key + k: scale * c for k, c in right.items()}
        result = {}
        for i, x in left.items():
            for j, y in right.items():
                k = i + j
                result[k] = result.get(k, 0) + x * y
        return {k: c for k, c in result.items() if c}
    sign = 1 if op == "+" else -1
    for key, value in right.items():
        c = left.get(key, 0) + sign * value
        if c:
            left[key] = c
        else:
            left.pop(key, None)
    return left


def _fixed(poly, shift, stop, basis):
    mask = (1 << shift) - 1
    if stop == 1:
        return {k: c for k, c in poly.items() if k <= mask}
    sums = {0: stop}
    result = {}
    for k, c in poly.items():
        power = k >> shift
        if power not in sums:
            sums[power] = _constant(power, stop, basis)
        key = k & mask
        result[key] = result.get(key, 0) + c * sums[power]
    return {k: c for k, c in result.items() if c}


def _dependent(poly, shift, start, slopes, degree, scale, basis):
    mask = (1 << shift) - 1
    if not degree:
        # Every term is independent of the counter, so multiply by its stop.
        if not start and len(slopes) == 1:
            step, factor = slopes[0]
            return {k + step: c * factor for k, c in poly.items()}
        result = {k: c * start for k, c in poly.items()} if start else {}
        for step, factor in slopes:
            for k, c in poly.items():
                key = k + step
                result[key] = result.get(key, 0) + c * factor
    elif len(slopes) == 1 and slopes[0][1] == 1 and start <= 1:
        # S_p(x+1) = S_p(x) + x**p, including p = 0.
        step = slopes[0][0]
        result = {}
        for k, c in poly.items():
            power, key = k >> shift, k & mask
            divisor, coefficients = basis[power]
            if start:
                extra = key + step * power
                result[extra] = result.get(extra, 0) + c * scale
            weight = c * (scale // divisor)
            for value in coefficients:
                key += step
                if value:
                    result[key] = result.get(key, 0) + weight * value
    else:
        # Collect coefficients of the stop before substitution. One Horner
        # evaluation then serves all monomials referencing this loop.
        levels = [{} for _ in range(degree + 1)]
        for k, c in poly.items():
            divisor, coefficients = basis[k >> shift]
            weight = c * (scale // divisor)
            key = k & mask
            for level, value in zip(levels, coefficients):
                if value:
                    level[key] = level.get(key, 0) + weight * value
        if start:
            slopes.append((0, start))
        result = levels.pop()
        levels.insert(0, {})  # Every power sum has zero constant term.
        for target in reversed(levels):
            for step, factor in slopes:
                for k, c in result.items():
                    if c:
                        key = k + step
                        target[key] = target.get(key, 0) + c * factor
            result = target
    return {k: c for k, c in result.items() if c}


def solve(bounds, expr):
    """Return the exact sum without traversing the numeric loop ranges."""
    n = bounds[0][0]
    if not n or expr == 0:
        return 0
    if len(bounds) == 1 and type(expr) is int:
        return n * expr
    if n == 1:
        for row in bounds[1:]:
            if row[0] != 1:
                if not row[0]:
                    return 0
                break
        else:
            return _origin(expr)

    basis = _basis()
    poly = _expand(expr)
    multiplier = denominator = 1
    for i in range(len(bounds) - 1, 0, -1):
        if not poly:
            return 0
        row = bounds[i]
        shift = 4 * i
        degree = max(poly) >> shift
        slopes = [(1 << (4 * j), v) for j, v in enumerate(row[1:]) if v]
        if not slopes:
            if not row[0]:
                return 0
            if not degree:
                multiplier *= row[0]
            else:
                poly = _fixed(poly, shift, row[0], basis)
        else:
            # Least common multiples of all denominators up to this degree.
            scale = (1, 2, 6, 12, 60, 60, 420, 840, 2520, 2520)[degree]
            denominator *= scale
            poly = _dependent(poly, shift, row[0], slopes, degree, scale, basis)
    if n == 1:
        total = poly.get(0, 0)
    else:
        total = sum(c * _constant(power, n, basis) for power, c in poly.items())
    return total * multiplier // denominator
