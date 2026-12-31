"""Sum integer polynomials over nonnegative affine loop bounds."""


def _basis(k):
    # S_k(n) = sum(x**k for x in range(n)). Each row contains its
    # denominator and the numerator coefficients of n, n**2, ... .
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
    if not k:
        return n
    if k == 1:
        return n * (n - 1) // 2
    if k == 2:
        return n * (n - 1) * (2 * n - 1) // 6
    if k == 3:
        return (n * (n - 1) // 2) ** 2
    denominator, coefficients = _basis(k)
    value = 0
    for c in reversed(coefficients):
        value = (value + c) * n
    return value // denominator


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


def _expand(expr, zero):
    # Four bits per exponent. The total degree never exceeds ten.
    if type(expr) is int:
        return {0: expr} if expr else {}
    if expr[0] == "var":
        unit = 1 << (4 * expr[1])
        return {} if unit & zero else {unit: 1}
    op, a, b = expr
    if op == "-" and a == b:
        return {}
    left = _expand(a, zero)
    if op == "*" and not left:
        return {}
    right = left if a == b else _expand(b, zero)
    if op == "*":
        if not right:
            return {}
        if len(left) == 1:
            k, v = next(iter(left.items()))
            return {k + j: v * w for j, w in right.items()}
        if len(right) == 1:
            k, v = next(iter(right.items()))
            return {k + j: v * w for j, w in left.items()}
        result = {}
        for i, v in left.items():
            for j, w in right.items():
                key = i + j
                result[key] = result.get(key, 0) + v * w
        return {k: v for k, v in result.items() if v}
    if left is right:
        return {k: 2 * v for k, v in left.items()}
    sign = 1 if op == "+" else -1
    for key, v in right.items():
        value = left.get(key, 0) + sign * v
        if value:
            left[key] = value
        else:
            left.pop(key, None)
    return left


def _constant_stop(poly, shift, stop):
    # A numerical range needs no new denominator. Reuse its exact moments.
    if stop == 1:
        # This index was substituted by zero in the expression and bounds.
        return poly
    result = {}
    mask = (1 << shift) - 1
    moments = {0: stop}
    for key, coeff in poly.items():
        power = key >> shift
        value = moments.get(power)
        if value is None:
            value = _moment(stop, power)
            moments[power] = value
        outer = key & mask
        result[outer] = result.get(outer, 0) + coeff * value
    return {k: v for k, v in result.items() if v}


def _linear_product(poly, base, slopes):
    product = {k: v * base for k, v in poly.items()} if base else {}
    for unit, rate in slopes:
        for k, v in poly.items():
            key = k + unit
            product[key] = product.get(key, 0) + v * rate
    return {k: v for k, v in product.items() if v}


def _line(k, base, unit, rate, denominator):
    # Translate S_k(x) to S_k(base + x), then scale x to rate * x.
    divisor, coefficients = _basis(k)
    if base <= 1:
        values = [0, *coefficients]
        if base:
            values[k] += divisor
    else:
        values = [coefficients[-1]]
        for c in reversed((0,) + coefficients[:-1]):
            values.append(values[-1])
            for j in range(len(values) - 2, 0, -1):
                values[j] = base * values[j] + values[j - 1]
            values[0] = base * values[0] + c
    factor = denominator // divisor
    terms = []
    for j, c in enumerate(values):
        if c:
            terms.append((j * unit, c * factor))
        factor *= rate
    return terms


def _one_slope(poly, shift, base, slope, denominator):
    mask = (1 << shift) - 1
    unit, rate = slope
    result = {}
    cache = {}
    for key, coeff in poly.items():
        power = key >> shift
        terms = cache.get(power)
        if terms is None:
            terms = _line(power, base, unit, rate, denominator)
            cache[power] = terms
        outer = key & mask
        for delta, weight in terms:
            target = outer + delta
            result[target] = result.get(target, 0) + coeff * weight
    return {k: v for k, v in result.items() if v}


def _several_slopes(poly, shift, base, slopes, degree, denominator):
    # Group by power of the affine stop. A single Horner evaluation shares
    # products between every monomial being summed at this nesting level.
    layers = [{} for _ in range(degree + 1)]
    mask = (1 << shift) - 1
    for key, coeff in poly.items():
        divisor, coefficients = _basis(key >> shift)
        coeff *= denominator // divisor
        outer = key & mask
        for layer, c in zip(layers, coefficients):
            if c:
                layer[outer] = layer.get(outer, 0) + c * coeff
    result = {}
    for layer in reversed(layers):
        for key, value in layer.items():
            result[key] = result.get(key, 0) + value
        result = _linear_product(result, base, slopes)
    return result


def solve(bounds, expr):
    n = bounds[0][0]
    if not n or expr == 0:
        return 0
    if n == 1:
        # Until a wider range appears, the only prefix is all zeros.
        for row in bounds[1:]:
            if not row[0]:
                return 0
            if row[0] > 1:
                break
        else:
            return _origin(expr)
    if len(bounds) == 1:
        if type(expr) is int:
            return n * expr
        if expr[0] == "var":
            return n * (n - 1) // 2
        return sum(v * _moment(n, k) for k, v in _expand(expr, 0).items())

    # All slopes are nonnegative. The simultaneous largest prefix is valid
    # until an empty stop proves that no complete position can exist.
    maxima = []
    plans = []
    zero = 0
    for i, row in enumerate(bounds):
        base = row[0]
        stop = base
        slopes = []
        for j in range(i):
            rate = row[j + 1]
            if rate and maxima[j]:
                stop += rate * maxima[j]
                slopes.append((1 << (4 * j), rate))
        if not stop:
            return 0
        if stop == 1:
            zero |= 1 << (4 * i)
        maxima.append(stop - 1)
        plans.append((base, slopes))

    poly = _expand(expr, zero)
    scale = 1
    for i in range(len(bounds) - 1, 0, -1):
        if not poly:
            return 0
        shift = 4 * i
        base, slopes = plans[i]
        if not slopes:
            poly = _constant_stop(poly, shift, base)
            continue
        degree = max(poly) >> shift
        if not degree:
            poly = _linear_product(poly, base, slopes)
            continue
        # Least common multiple of all basis denominators through degree.
        denominator = (1, 2, 6, 12, 60, 60, 420, 840, 2520, 2520)[degree]
        scale *= denominator
        if len(slopes) == 1:
            poly = _one_slope(poly, shift, base, slopes[0], denominator)
        else:
            poly = _several_slopes(poly, shift, base, slopes, degree, denominator)

    return sum(v * _moment(n, k) for k, v in poly.items()) // scale
