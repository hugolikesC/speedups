"""Exact integer sums over nonnegative affine ranges."""


def _rule(k):
    """Numerator coefficients from power one upward for sum(i**k, i < n)."""
    # The denominator and coefficients give zero at n=0 and first difference n**k.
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
    )[k]


def _moment(n, k):
    """Sum powers at a constant limit, with no loop over positions."""
    if k == 0:
        return n
    if k == 1:
        return n * (n - 1) // 2
    if k == 2:
        return n * (n - 1) * (2 * n - 1) // 6
    if k == 3:
        return (n * (n - 1) // 2) ** 2
    denominator, coeffs = _rule(k)
    total = 0
    for c in reversed(coeffs):
        total = (total + c) * n
    return total // denominator


def _expand(expr, maxima):
    """Four bits per exponent. Adding packed monomials multiplies them."""
    if type(expr) is int:
        return {0: expr} if expr else {}
    if expr[0] == "var":
        i = expr[1]
        return {1 << (4 * i): 1} if maxima[i] else {}
    op, x, y = expr
    left = _expand(x, maxima)
    if op == "*" and not left:
        return {}
    right = _expand(y, maxima)
    if op == "*":
        if not right:
            return {}
        if len(right) == 1:
            left, right = right, left
        if len(left) == 1:
            # A monomial translates the keys injectively.
            i, a = next(iter(left.items()))
            if not i and a == 1:
                return right
            return {i + j: a * b for j, b in right.items()}
        result = {}
        for i, a in left.items():
            for j, b in right.items():
                result[i + j] = result.get(i + j, 0) + a * b
        return {i: a for i, a in result.items() if a}
    for i, b in right.items():
        value = left.get(i, 0) + (b if op == "+" else -b)
        if value:
            left[i] = value
        else:
            del left[i]
    return left


def _shifted(k, constant):
    """Integer numerator of the kth moment at x, x+1 or x+2."""
    den, coeffs = _rule(k)
    values = [0, *coeffs]
    if constant:
        # The extra summand at x contributes x**k, including x**0 = 1.
        values[k] += den
        if constant == 2:
            # The second extra summand is (x+1)**k.
            choose = 1
            for j in range(k + 1):
                values[j] += den * choose
                choose = choose * (k - j) // (j + 1)
    return den, tuple((j, v) for j, v in enumerate(values) if v)


def _linear(source, form, result):
    """Accumulate source times one affine form into a separate polynomial."""
    for symbol, factor in form:
        for key, value in source.items():
            if value:
                dest = key + symbol
                result[dest] = result.get(dest, 0) + factor * value
    return result


def _eliminate(poly, shift, degree, constant, slopes, cache):
    """Return an integer numerator and a shared denominator for this loop."""
    if not degree:
        # The variable is unused, but the number of visits depends on the prefix.
        if len(slopes) == 1 and not constant:
            symbol, factor = slopes[0]
            return {k + symbol: v * factor for k, v in poly.items()}, 1
        form = slopes + [(0, constant)] if constant else slopes
        return _linear(poly, form, {}), 1
    # LCM of all moment denominators through the largest exponent in this loop.
    scale = (1, 2, 6, 12, 60, 60, 420, 840, 2520, 2520)[degree]
    mask = (1 << shift) - 1
    if len(slopes) == 1 and slopes[0][1] == 1 and constant <= 2:
        unit = slopes[0][0]
        result = {}
        for key, c in poly.items():
            k, outer = key >> shift, key & mask
            pair = (k, constant)
            rule = cache.get(pair)
            if rule is None:
                rule = cache[pair] = _shifted(k, constant)
            den, entries = rule
            factor = c * (scale // den)
            for j, v in entries:
                target = outer + j * unit
                result[target] = result.get(target, 0) + factor * v
    else:
        # Accumulate coefficients of each power of the same stop. Horner's
        # rule then needs only multiplication by a short affine form.
        powers = [{} for _ in range(degree + 1)]
        for key, c in poly.items():
            outer = key & mask
            den, coeffs = _rule(key >> shift)
            factor = c * (scale // den)
            for group, v in zip(powers, coeffs):
                if v:
                    group[outer] = group.get(outer, 0) + factor * v
        form = slopes + [(0, constant)] if constant else slopes
        result = powers.pop()
        while powers:
            result = _linear(result, form, powers.pop())
        result = _linear(result, form, {})
    return {key: v for key, v in result.items() if v}, scale


def solve(bounds, expr):
    """Sum expr over all complete positions, using only degree-bounded loops."""
    if not expr or not bounds[0][0]:
        return 0
    if len(bounds) == 1:
        n = bounds[0][0]
        if type(expr) is int:
            return n * expr
        if expr[0] == "var":
            return n * (n - 1) // 2
        return sum(c * _moment(n, k) for k, c in _expand(expr, (n - 1,)).items())

    # Nonnegative slopes make the componentwise largest prefix attainable.
    maxima, plan = [], []
    for row in bounds:
        top = row[0]
        slopes = []
        for j, a in enumerate(row[1:]):
            if a and maxima[j]:
                top += a * maxima[j]
                slopes.append((1 << (4 * j), a))
        if not top:
            return 0
        maxima.append(top - 1)
        plan.append((row[0], slopes))

    poly = _expand(expr, maxima)
    multiplier = denominator = 1
    moments, shifted = {}, {}
    for i in range(len(bounds) - 1, 0, -1):
        if not poly:
            return 0
        constant, slopes = plan[i]
        shift = 4 * i
        degree = max(poly) >> shift
        if slopes:
            poly, scale = _eliminate(poly, shift, degree, constant, slopes, shifted)
            denominator *= scale
        elif not degree:
            # No remaining factor observes this independent coordinate.
            multiplier *= constant
        else:
            values = moments.get(constant)
            if values is None:
                values = moments[constant] = [constant] + [None] * 9
            result = {}
            mask = (1 << shift) - 1
            for key, c in poly.items():
                k, outer = key >> shift, key & mask
                value = values[k]
                if value is None:
                    value = values[k] = _moment(constant, k)
                result[outer] = result.get(outer, 0) + c * value
            poly = result
    # Only the outer exponent remains. No more polynomial allocation is needed.
    n = bounds[0][0]
    values = moments.get(n)
    total = 0
    for k, c in poly.items():
        value = values[k] if values is not None else None
        total += c * (_moment(n, k) if value is None else value)
    return total * multiplier // denominator
