"""Exact sums over nested affine bounds using sparse powers and integer moments."""


def _collect(out, expr, strides, factor, tag):
    # One hex digit per variable. Total degree never reaches sixteen, so
    # adding tags implements multiplication without carries between fields.
    while factor:
        if type(expr) is int:
            factor *= expr
            break
        op = expr[0]
        if op == "var":
            tag += strides[expr[1]]
            break
        _, a, b = expr
        if op != "*":
            _collect(out, b, strides, factor if op == "+" else -factor, tag)
            expr = a
        elif type(a) is int:
            factor *= a
            expr = b
        elif type(b) is int:
            factor *= b
            expr = a
        elif a[0] == "var":
            tag += strides[a[1]]
            expr = b
        elif b[0] == "var":
            tag += strides[b[1]]
            expr = a
        else:
            # Only a product of two compound expressions needs separate maps.
            left, right = {}, {}
            _collect(left, a, strides, factor, tag)
            if left:
                _collect(right, b, strides, 1, 0)
                for x, u in left.items():
                    for y, v in right.items():
                        k = x + y
                        total = out.get(k, 0) + u * v
                        if total:
                            out[k] = total
                        else:
                            del out[k]
            return
    if factor:
        total = out.get(tag, 0) + factor
        if total:
            out[tag] = total
        else:
            del out[tag]


def _moments(n, degree):
    """Power sums on range(n), factored around u = n(n-1)."""
    sums = [n]
    if degree == 0:
        return sums
    u = n * (n - 1)
    sums.append(u // 2)
    if degree > 1:
        v = 2 * n - 1
        sums.append(u * v // 6)
    if degree > 2:
        square = u * u
        sums.append(square // 4)
    if degree > 3:
        sums.append(u * v * (3 * u - 1) // 30)
    if degree > 4:
        sums.append(square * (2 * u - 1) // 12)
    if degree > 5:
        sums.append(u * v * (3 * square - 3 * u + 1) // 42)
    if degree > 6:
        sums.append(square * (3 * square - 4 * u + 2) // 24)
    if degree > 7:
        sums.append(u * v * (5 * square * (u - 2) + 9 * u - 3) // 90)
    if degree > 8:
        sums.append(square * (square * (2 * u - 5) + 6 * u - 3) // 20)
    return sums


def _shifted(k, c):
    """Denominator and ascending numerator coefficients of S_k(c + z)."""
    if k == 0:
        return 1, (c, 1)
    if k == 1:
        return 2, (c * (c - 1), 2 * c - 1, 1)
    if k == 2:
        u = c * (c - 1)
        return 6, (u * (2 * c - 1), 6 * u + 1, 6 * c - 3, 2)
    if k == 3:
        u = c * (c - 1)
        return 4, (u * u, 2 * u * (2 * c - 1), 6 * u + 1, 4 * c - 2, 1)

    # Higher powers are uncommon. Translate their coefficients in place.
    den, coeffs = (
        (30, (0, -1, 0, 10, -15, 6)),
        (12, (0, 0, -1, 0, 5, -6, 2)),
        (42, (0, 1, 0, -7, 0, 21, -21, 6)),
        (24, (0, 0, 2, 0, -7, 0, 14, -12, 3)),
        (90, (0, -3, 0, 20, 0, -42, 0, 60, -45, 10)),
    )[k - 4]
    if c == 0:
        return den, coeffs
    shifted = list(coeffs)
    if c == 1:
        shifted[k] += den
    else:
        for first in range(k, -1, -1):
            for j in range(first, k + 1):
                shifted[j] += c * shifted[j + 1]
    return den, shifted


def _two(poly, n, c, slope, extra=None):
    """Contract a pair of axes and an optional independent third axis."""
    if not slope:
        if not c:
            return 0
        if extra is not None:
            degree = max(max(k & 15, (k >> 4) & 15, k >> 8) for k in poly)
            x = _moments(n, degree)
            y = x if c == n else _moments(c, degree)
            z = x if extra == n else y if extra == c else _moments(extra, degree)
            return sum(v * x[k & 15] * y[(k >> 4) & 15] * z[k >> 8]
                       for k, v in poly.items())
        px = max(k & 15 for k in poly)
        py = max(poly) >> 4
        if n == c:
            x = y = _moments(n, max(px, py))
        else:
            x, y = _moments(n, px), _moments(c, py)
        return sum(v * x[k & 15] * y[k >> 4] for k, v in poly.items())

    if extra is None:
        degree = max((k & 15) + (k >> 4) for k in poly) + 1
        sums = _moments(n, degree)
    else:
        # One moment table covers both fixed ranges when they are equal.
        degree = max((k & 15) + ((k >> 4) & 15) for k in poly) + 1
        spare = max(poly) >> 8
        if extra == n:
            sums = independent = _moments(n, max(degree, spare))
        else:
            sums = _moments(n, degree)
            independent = _moments(extra, spare)
    total = 0
    cache = None
    for tag, value in poly.items():
        i, k = tag & 15, tag >> 4
        if extra is not None:
            value *= independent[k >> 4]
            k &= 15
        if k == 0:
            moment = c * sums[i] + slope * sums[i + 1]
        elif k == 1:
            moment = (c * (c - 1) * sums[i] + slope * (2 * c - 1) * sums[i + 1]
                      + slope * slope * sums[i + 2]) // 2
        else:
            if cache is None:
                cache = [None] * degree
            if cache[k] is None:
                den, weights = _shifted(k, c)
                if slope != 1:
                    weights = tuple(w * slope**j for j, w in enumerate(weights))
                cache[k] = den, weights
            den, weights = cache[k]
            numerator = 0
            for j, weight in enumerate(weights):
                if weight:
                    numerator += weight * sums[i + j]
            moment = numerator // den
        total += value * moment
    return total


def _eliminate(poly, row):
    """Remove one inner dimension, retaining a single common denominator."""
    shift = 4 * (len(row) - 1)
    mask = (1 << shift) - 1
    highest = max(poly) >> shift
    c = row[0]
    linear = [(1 << (4 * i), v) for i, v in enumerate(row[1:]) if v]
    out = {}
    if not linear:
        sums = _moments(c, highest)
        for tag, value in poly.items():
            key = tag & mask
            out[key] = out.get(key, 0) + value * sums[tag >> shift]
        return out, 1

    if highest == 0:
        # An unused axis contributes its affine length, including zero.
        if c:
            out = {tag: c * value for tag, value in poly.items()}
        for stride, slope in linear:
            for tag, value in poly.items():
                key = tag + stride
                out[key] = out.get(key, 0) + slope * value
        return out, 1

    # Least common multiple of the power-sum denominators through highest.
    scale = (1, 2, 6, 12, 60, 60, 420, 840)[highest]
    translated = [None] * (highest + 1)
    if len(linear) == 1:
        # No multivariate powers or temporary polynomial for one dependency.
        stride, slope = linear[0]
        for tag, value in poly.items():
            key, k = tag & mask, tag >> shift
            weights = translated[k]
            if weights is None:
                den, weights = _shifted(k, c)
                multiplier = scale // den
                if slope != 1:
                    weights = tuple(w * multiplier * slope**j for j, w in enumerate(weights))
                elif multiplier != 1:
                    weights = tuple(w * multiplier for w in weights)
                translated[k] = weights
            for weight in weights:
                if weight:
                    out[key] = out.get(key, 0) + value * weight
                key += stride
        return out, scale

    # For several parents, build each power of the linear part just once.
    powers = [((0, 1),), linear]
    for _ in range(highest):
        terms = {}
        for x, u in powers[-1]:
            for y, v in linear:
                key = x + y
                terms[key] = terms.get(key, 0) + u * v
        powers.append(tuple(terms.items()))
    for tag, value in poly.items():
        key, k = tag & mask, tag >> shift
        terms = translated[k]
        if terms is None:
            den, weights = _shifted(k, c)
            multiplier = scale // den
            terms = translated[k] = tuple(
                (delta, weight * v * multiplier)
                for j, weight in enumerate(weights) if weight
                for delta, v in powers[j]
            )
        for delta, weight in terms:
            index = key + delta
            out[index] = out.get(index, 0) + value * weight
    return out, scale


def solve(bounds, expr):
    n = bounds[0][0]
    if not n:
        return 0
    dimensions = len(bounds)
    strides = (1, 16, 256, 4096, 65536)
    extra = None
    if dimensions >= 2:
        c, slope = bounds[1]
        if not c and not slope:
            return 0
    if dimensions == 3:
        # If one axis is independent, encode its exponent in the high digit
        # up front. No polynomial needs to be copied or transposed later.
        stop, first, second = bounds[2]
        if not first and not second:
            if not stop:
                return 0
            extra = stop
        elif not slope and not (first and second):
            if first:
                strides = (1, 256, 16)
                extra, c, slope = c, stop, first
            else:
                strides = (256, 1, 16)
                extra, n, c, slope = n, c, stop, second
    poly = {}
    _collect(poly, expr, strides, 1, 0)
    if not poly:
        return 0
    if dimensions == 1:
        sums = _moments(n, max(poly))
        return sum(v * sums[k] for k, v in poly.items())
    if dimensions == 2 or extra is not None:
        return _two(poly, n, c, slope, extra)

    denominator = 1
    for i in range(dimensions - 1, 1, -1):
        if not any(bounds[i]):
            return 0
        poly, scale = _eliminate(poly, bounds[i])
        denominator *= scale
    return _two(poly, n, c, slope) // denominator
