"""Exact polynomial elimination for nested, nonnegative affine ranges."""


def _expand(expr, memo):
    # Four bits per variable. Products add packed exponents without carries.
    if type(expr) is int:
        return {0: expr} if expr else {}
    if expr[0] == "var":
        return {1 << (4 * expr[1]): 1}

    found = memo.get(expr)
    if found is not None:
        return found
    op, a, b = expr
    if op == "-" and a == b:
        return {}
    left = _expand(a, memo)
    if op == "*" and not left:
        return {}
    right = left if a == b else _expand(b, memo)

    if op == "*":
        if len(left) > len(right):
            left, right = right, left
        if not left:
            result = {}
        elif len(left) == 1:
            (shift, scale), = left.items()
            result = {k + shift: scale * value for k, value in right.items()}
        else:
            result = {}
            for k, v in left.items():
                for j, w in right.items():
                    key = k + j
                    result[key] = result.get(key, 0) + v*w
            result = {k: v for k, v in result.items() if v}
    else:
        result = left.copy()
        sign = 1 if op == "+" else -1
        for key, value in right.items():
            value = result.get(key, 0) + sign * value
            if value:
                result[key] = value
            else:
                result.pop(key, None)

    # Cached dictionaries are never modified by a parent.
    memo[expr] = result
    return result


def _series(power):
    # Denominator and ascending numerator coefficients of S_p(m) for
    # 0 <= j < m. These have S_p(0) = 0 and S_p(m+1) - S_p(m) = m**p.
    return (
        (1, (0, 1)),
        (2, (0, -1, 1)),
        (6, (0, 1, -3, 2)),
        (4, (0, 0, 1, -2, 1)),
        (30, (0, -1, 0, 10, -15, 6)),
        (12, (0, 0, -1, 0, 5, -6, 2)),
        (42, (0, 1, 0, -7, 0, 21, -21, 6)),
        (24, (0, 0, 2, 0, -7, 0, 14, -12, 3)),
        (90, (0, -3, 0, 20, 0, -42, 0, 60, -45, 10)),
        (20, (0, 0, -3, 0, 10, 0, -14, 0, 15, -10, 2)),
    )[power]


def _moment(n, power):
    if power == 0:
        return n
    if power == 1:
        return n * (n - 1) // 2
    if power == 2:
        return n * (n - 1) * (2*n - 1) // 6
    if power == 3:
        return (n * (n - 1) // 2) ** 2
    denominator, coeffs = _series(power)
    value = 0
    for coefficient in reversed(coeffs):
        value = value * n + coefficient
    return value // denominator


def _translated(power, offset, scale):
    """Sparse coefficients of scale * S_power(offset + z)."""
    denominator, coeffs = _series(power)
    if offset:
        coeffs = list(coeffs)
        if offset == 1:
            # Increasing the stop by one adds the endpoint z**power.
            coeffs[power] += denominator
        else:
            # Successive Horner steps with multiplier (z + offset).
            for first in range(power, -1, -1):
                for j in range(first, power + 1):
                    coeffs[j] += offset * coeffs[j + 1]
    factor = scale // denominator
    return [(j, c * factor) for j, c in enumerate(coeffs) if c]


def _fixed(poly, shift, stop):
    # Only the zeroth power contributes if the sole possible index is zero.
    if stop == 1:
        return {key: c for key, c in poly.items() if key < (1 << shift)}
    known = {0: stop}
    mask = (1 << shift) - 1
    out = {}
    for key, c in poly.items():
        power = key >> shift
        factor = known.get(power)
        if factor is None:
            factor = known[power] = _moment(stop, power)
        outer = key & mask
        out[outer] = out.get(outer, 0) + c * factor
    return out


def _one_variable(poly, shift, offset, bit, slope, scale):
    """A stop depending on one outer position simply shifts its exponent."""
    mask = (1 << shift) - 1
    known = {}
    out = {}
    for key, c in poly.items():
        power = key >> shift
        terms = known.get(power)
        if terms is None:
            row = _translated(power, offset, scale)
            if bit == slope == 1:
                terms = row
            elif slope == 1:
                terms = [(j * bit, v) for j, v in row]
            else:
                terms = [(j * bit, v * slope**j) for j, v in row]
            known[power] = terms
        outer = key & mask
        for delta, factor in terms:
            dest = outer + delta
            out[dest] = out.get(dest, 0) + c * factor
    return out


def _add_linear(target, poly, dependencies):
    """Add the product of a polynomial and the variable part of a stop."""
    for key, c in poly.items():
        if c:
            for bit, slope in dependencies:
                dest = key + bit
                target[dest] = target.get(dest, 0) + c * slope


def _several_variables(poly, shift, offset, dependencies, scale, highest):
    """Collect the outer polynomial for each power of the same linear form."""
    mask = (1 << shift) - 1
    layers = [{} for _ in range(highest + 2)]
    known = {}
    for key, c in poly.items():
        power = key >> shift
        terms = known.get(power)
        if terms is None:
            terms = known[power] = _translated(power, offset, scale)
        outer = key & mask
        for j, factor in terms:
            layer = layers[j]
            layer[outer] = layer.get(outer, 0) + c * factor

    # Horner's rule substitutes the linear form once for the entire sum.
    result = layers.pop()
    while layers:
        lower = layers.pop()
        _add_linear(lower, result, dependencies)
        result = lower
    return result


def _quadratic(poly, n, bound):
    # The remaining keys encode 1, x, y, x*x, x*y and y*y respectively.
    for key in poly:
        if key not in (0, 1, 16, 2, 17, 32):
            return None
    base, slope = bound
    first = n * (n - 1) // 2
    count = base * n + slope * first
    if len(poly) == 1 and 0 in poly:
        return poly[0] * count

    # For a row of width w = base + slope*x, twice its sum of y
    # is w*(w-1), and three times its sum of y*y is (2*w-1)*sum(y).
    second = first * (2*n - 1) // 3
    x = base * first + slope * second
    y = ((base - 1) * count + slope * x) // 2
    get = poly.get
    value = get(0, 0) * count + get(1, 0) * x + get(16, 0) * y
    if 2 in poly or 17 in poly or 32 in poly:
        xx = base * second + slope * first * first
        xy = ((base - 1) * x + slope * xx) // 2
        yy = ((2*base - 1) * y + 2 * slope * xy) // 3
        value += get(2, 0) * xx + get(17, 0) * xy + get(32, 0) * yy
    return value


def _origin(expr):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return 0
    op, a, b = expr
    x, y = _origin(a), _origin(b)
    if op == "*":
        return x * y
    return x + y if op == "+" else x - y


def solve(bounds, expr):
    n = bounds[0][0]
    if not n:
        return 0
    if n == 1:
        for bound in bounds[1:]:
            if not bound[0]:
                return 0
            if bound[0] != 1:
                break
        else:
            return _origin(expr)

    poly = _expand(expr, {})
    multiplier = 1
    denominator = 1
    for i in range(len(bounds) - 1, 0, -1):
        if not poly:
            return 0
        bound = bounds[i]
        if i == 1 and len(poly) <= 6:
            total = _quadratic(poly, n, bound)
            if total is not None:
                return multiplier * total // denominator
        shift = 4 * i
        offset = bound[0]
        dependencies = [(1 << (4*j), slope) for j, slope in enumerate(bound[1:]) if slope]
        highest = max(poly) >> shift
        if not highest:
            # An unused position multiplies the current polynomial by its
            # stop. Carry any independent scalar outside all later sums.
            if not dependencies:
                if not offset:
                    return 0
                multiplier *= offset
                continue
            if not offset and len(dependencies) == 1:
                bit, slope = dependencies[0]
                multiplier *= slope
                poly = {key + bit: c for key, c in poly.items()}
                continue
            out = {key: offset * c for key, c in poly.items()} if offset else {}
            _add_linear(out, poly, dependencies)
        elif not dependencies:
            if not offset:
                return 0
            out = _fixed(poly, shift, offset)
        else:
            # Common multiple of all S_p denominators through this degree.
            scale = (1, 2, 6, 12, 60, 60, 420, 840, 2520, 2520)[highest]
            denominator *= scale
            if len(dependencies) == 1:
                bit, slope = dependencies[0]
                out = _one_variable(poly, shift, offset, bit, slope, scale)
            else:
                out = _several_variables(poly, shift, offset, dependencies, scale, highest)
        poly = {k: c for k, c in out.items() if c}

    if n == 1:
        total = poly.get(0, 0)
    else:
        total = sum(c * _moment(n, power) for power, c in poly.items())
    return multiplier * total // denominator
