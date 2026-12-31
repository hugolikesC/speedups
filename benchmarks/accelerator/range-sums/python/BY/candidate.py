"""Sum a sparse integer polynomial over nested, nonnegative affine ranges."""


def _expand(expr):
    # Each field has four bits. Even after all eliminations the total
    # degree is at most ten, so code addition cannot carry across fields.
    if type(expr) is int:
        return {0: expr} if expr else {}
    if expr[0] == "var":
        return {1 << (4 * expr[1]): 1}
    op, x, y = expr

    left = _expand(x)
    if not left and op == "*":
        return {}
    right = _expand(y)
    if op == "*":
        if not right:
            return {}
        if len(right) == 1:
            shift, factor = right.popitem()
            return {key + shift: value * factor for key, value in left.items()}
        if len(left) == 1:
            shift, factor = left.popitem()
            return {key + shift: value * factor for key, value in right.items()}
        result = {}
        for a, u in left.items():
            for b, v in right.items():
                key = a + b
                result[key] = result.get(key, 0) + u * v
        return {k: v for k, v in result.items() if v}
    for key, value in right.items():
        total = left.get(key, 0) + (value if op == "+" else -value)
        if total:
            left[key] = total
        else:
            del left[key]
    return left


def _power(r):
    # Denominator and ascending numerator coefficients for sum(k**r, k<n).
    # Each polynomial vanishes at zero and its forward difference is n**r.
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
    )[r]


def _moment(n, r):
    if r == 0:
        return n
    if r == 1:
        return n * (n - 1) // 2
    if r == 2:
        return n * (n - 1) * (2 * n - 1) // 6
    if r == 3:
        return (n * (n - 1) // 2) ** 2
    denominator, coeffs = _power(r)
    value = 0
    for c in reversed(coeffs):
        value = value * n + c
    return value // denominator


def _fixed(poly, shift, top, n):
    mask = (1 << shift) - 1
    if n == 1:
        return {key: value for key, value in poly.items() if key <= mask}
    sums = [None] * (top + 1)
    sums[0] = n
    result = {}
    for key, value in poly.items():
        r = key >> shift
        scale = sums[r]
        if scale is None:
            scale = sums[r] = _moment(n, r)
        base = key & mask
        result[base] = result.get(base, 0) + value * scale
    return result


def _translated(r, c, slope):
    # Numerator of the r-th power sum at c + slope*x.
    if not r:
        return c, slope
    if r == 1:
        return c * (c - 1), (2 * c - 1) * slope, slope * slope
    if r == 2:
        return (c * (c - 1) * (2 * c - 1), (6 * c * (c - 1) + 1) * slope,
                3 * (2 * c - 1) * slope**2, 2 * slope**3)
    divisor, coeffs = _power(r)
    if not c and slope == 1:
        return coeffs
    out = list(coeffs)
    if c == 1:
        # Extending by one position adds x**r before rescaling x.
        out[r] += divisor
    elif c:
        # In-place Taylor shift by c using repeated multiply-adds.
        for start in range(r, -1, -1):
            for i in range(start, r + 1):
                out[i] += c * out[i + 1]
    if slope != 1:
        factor = slope
        for i in range(1, r + 2):
            out[i] *= factor
            factor *= slope
    return out


def _single(poly, shift, top, c, axis, slope, denominator):
    # Each distinct inner exponent needs just one translated coefficient row.
    mask = (1 << shift) - 1
    result = {}
    if top <= 1:
        # The only possible sums are L and L(L-1)/2 for L = c + slope*x.
        flat = c * denominator, slope * denominator
        linear = c * (c - 1), (2 * c - 1) * slope
        square = slope * slope
        for key, value in poly.items():
            if key > mask:
                key &= mask
                a, b = linear
                high = key + 2 * axis
                result[high] = result.get(high, 0) + square * value
            else:
                a, b = flat
            if a:
                result[key] = result.get(key, 0) + a * value
            key += axis
            result[key] = result.get(key, 0) + b * value
        return result
    rows = [None] * (top + 1)
    for key, value in poly.items():
        r = key >> shift
        row = rows[r]
        if row is None:
            scale = denominator // _power(r)[0]
            coeffs = _translated(r, c, slope)
            row = rows[r] = tuple((j * axis, a * scale)
                                  for j, a in enumerate(coeffs) if a)
        base = key & mask
        for delta, multiplier in row:
            new = base + delta
            result[new] = result.get(new, 0) + value * multiplier
    return result


def _multiple(poly, shift, top, c, axes, denominator):
    # Collect the coefficients of each power of the whole stop, then
    # substitute its affine expression with a single Horner pass.
    mask = (1 << shift) - 1
    levels = [{} for _ in range(top + 2)]
    for key, value in poly.items():
        divisor, coeffs = _power(key >> shift)
        scale = value * (denominator // divisor)
        base = key & mask
        for j, coefficient in enumerate(coeffs):
            if coefficient:
                level = levels[j]
                level[base] = level.get(base, 0) + coefficient * scale

    if c:
        axes.append((0, c))
    result = levels.pop()
    while levels:
        target = levels.pop()
        for key, value in result.items():
            if value:
                for delta, multiplier in axes:
                    new = key + delta
                    target[new] = target.get(new, 0) + value * multiplier
        result = target
    return result


def _pair(poly, n, c, m):
    # Over 0 <= y < c + m*x the y and y**2 sums are the count times
    # (c+m*x-1)/2 and the y sum times (2*c+2*m*x-1)/3, respectively.
    first = n * (n - 1) // 2
    second = first * (2 * n - 1) // 3
    count = c * n + m * first
    x = c * first + m * second
    y = ((c - 1) * count + m * x) // 2
    get = poly.get
    total = get(0, 0) * count + get(1, 0) * x + get(16, 0) * y
    if 2 in poly or 17 in poly or 32 in poly:
        xx = c * second + m * first * first
        xy = ((c - 1) * x + m * xx) // 2
        yy = ((2 * c - 1) * y + 2 * m * xy) // 3
        total += get(2, 0) * xx + get(17, 0) * xy + get(32, 0) * yy
    return total


def solve(bounds, expr):
    """Return the exact scalar sum, with no loop over any numeric stop."""
    n = bounds[0][0]
    if not n or expr == 0:
        return 0
    if len(bounds) == 1:
        if type(expr) is int:
            return expr * n
        if expr[0] == "var":
            return n * (n - 1) // 2
    poly = _expand(expr)
    if not poly:
        return 0
    factor = denominator = 1
    for i in range(len(bounds) - 1, 0, -1):
        row = bounds[i]
        c = row[0]
        if i == 1 and all(key in (0, 1, 2, 16, 17, 32) for key in poly):
            return _pair(poly, n, c, row[1]) * factor // denominator
        shift = 4 * i
        top = max(poly) >> shift
        slopes = row[1:]
        if not any(slopes):
            if not c:
                return 0
            if not top:
                factor *= c
                continue
            poly = _fixed(poly, shift, top, c)
        else:
            axes = [(1 << (4 * j), v) for j, v in enumerate(slopes) if v]
            # Least common multiple of power-sum denominators through top.
            divisor = (1, 2, 6, 12, 60, 60, 420, 840, 2520, 2520)[top]
            denominator *= divisor
            if len(axes) == 1:
                axis, slope = axes[0]
                if not top and not c:
                    poly = {k + axis: v * slope for k, v in poly.items()}
                    continue
                poly = _single(poly, shift, top, c, axis, slope, divisor)
            else:
                poly = _multiple(poly, shift, top, c, axes, divisor)
        poly = {k: v for k, v in poly.items() if v}
        if not poly:
            return 0

    total = 0
    for exponent, coefficient in poly.items():
        total += coefficient * _moment(n, exponent)
    return total * factor // denominator
