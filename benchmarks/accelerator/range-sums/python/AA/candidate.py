"""Sum integer polynomials over nonnegative affine range bounds."""


def _power_rows():
    # Row k is (denominator, numerators in increasing powers n through
    # n**(k+1)) for the sum of j**k over range(n). All constant terms vanish.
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


def _expand(expr):
    # Each four-bit digit holds one exponent. Total degree never exceeds
    # ten, so addition of keys multiplies monomials without any carries.
    if type(expr) is int:
        return {0: expr} if expr else {}
    if expr[0] == "var":
        return {1 << (4 * expr[1]): 1}
    op, left, right = expr
    same = left == right
    if same and op == "-":
        return {}
    a = _expand(left)
    if op == "*" and not a:
        return {}
    if same and op == "+":
        return {k: v + v for k, v in a.items()}
    b = a if same else _expand(right)
    if op == "*":
        if not b:
            return {}
        if len(a) == 1 or len(b) == 1:
            if len(b) == 1:
                a, b = b, a
            (shift, scale), = a.items()
            return {k + shift: v * scale for k, v in b.items()}
        out = {}
        for i, x in a.items():
            for j, y in b.items():
                k = i + j
                out[k] = out.get(k, 0) + x * y
        return {k: v for k, v in out.items() if v}
    for k, v in b.items():
        value = a.get(k, 0) + (v if op == "+" else -v)
        if value:
            a[k] = value
        else:
            del a[k]
    return a


def _moment(stop, exponent, rows):
    if exponent == 0:
        return stop
    if exponent == 1:
        return stop * (stop - 1) // 2
    den, coeffs = rows[exponent]
    total = 0
    for v in reversed(coeffs):
        total = total * stop + v
    return total * stop // den


def _constant(poly, shift, stop, degree, rows):
    mask = (1 << shift) - 1
    if stop == 1:
        return {k: v for k, v in poly.items() if k <= mask}
    sums = [None] * (degree + 1)
    result = {}
    for key, value in poly.items():
        exponent = key >> shift
        base = key & mask
        weight = sums[exponent]
        if weight is None:
            weight = sums[exponent] = _moment(stop, exponent, rows)
        result[base] = result.get(base, 0) + value * weight
    return {k: v for k, v in result.items() if v}


def _dependent(poly, shift, terms, degree, rows, scale):
    if not degree:
        # The body is independent of this position. Only its multiplicity
        # remains, so multiply once by the affine bound.
        if len(terms) == 1:
            offset, c = terms[0]
            return {base + offset: value * c for base, value in poly.items()}
        result = {}
        for offset, c in terms:
            for base, value in poly.items():
                key = base + offset
                result[key] = result.get(key, 0) + c * value
        return {k: v for k, v in result.items() if v}
    mask = (1 << shift) - 1
    # For a stop of x or x+1 just shift exponents. Including the endpoint
    # adds x**k, including the constant 1 when k is zero.
    if len(terms) == 1 and terms[0][1] == 1:
        offset = terms[0][0]
        include = False
    elif len(terms) == 2 and terms[0] == (0, 1) and terms[1][1] == 1:
        offset = terms[1][0]
        include = True
    else:
        offset = None
    if offset is not None:
        out = {}
        for key, value in poly.items():
            base = key & mask
            k = key >> shift
            if include:
                end = base + k * offset
                out[end] = out.get(end, 0) + value * scale
            den, coeffs = rows[k]
            weight = value * (scale // den)
            for c in coeffs:
                base += offset
                if c:
                    out[base] = out.get(base, 0) + c * weight
        return {k: v for k, v in out.items() if v}

    # Layer j is the polynomial coefficient of stop**j. Combine terms
    # with the same outer exponents before substituting the affine stop.
    layers = [{} for _ in range(degree + 2)]
    for key, value in poly.items():
        base = key & mask
        den, coeffs = rows[key >> shift]
        weight = value * (scale // den)
        for j, c in enumerate(coeffs, 1):
            if c:
                dest = layers[j]
                dest[base] = dest.get(base, 0) + c * weight

    # Horner evaluation only ever multiplies by a linear polynomial.
    for j in range(degree + 1, 0, -1):
        dest = layers[j - 1]
        for base, value in layers[j].items():
            if value:
                for offset, c in terms:
                    k = base + offset
                    dest[k] = dest.get(k, 0) + value * c
    return {k: v for k, v in layers[0].items() if v}


def solve(bounds, expr):
    outer = bounds[0][0]
    if not outer:
        return 0
    if len(bounds) == 1:
        if type(expr) is int:
            return outer * expr
        if expr[0] == "var":
            return outer * (outer - 1) // 2
    poly = _expand(expr)
    rows = _power_rows()
    factor = denominator = 1
    for i in range(len(bounds) - 1, 0, -1):
        if not poly:
            return 0
        row = bounds[i]
        stop = row[0]
        shift = 4 * i
        degree = max(poly) >> shift
        if not any(row[1:]):
            if not stop:
                return 0
            if degree:
                poly = _constant(poly, shift, stop, degree, rows)
            else:
                factor *= stop
            continue
        terms = [(0, stop)] if stop else []
        for j, value in enumerate(row[1:]):
            if value:
                terms.append((1 << (4 * j), value))
        # Least common multiples of the denominators through each degree.
        scale = (1, 2, 6, 12, 60, 60, 420, 840, 2520, 2520)[degree]
        poly = _dependent(poly, shift, terms, degree, rows, scale)
        denominator *= scale
    if outer == 1:
        total = poly.get(0, 0)
    else:
        total = sum(v * _moment(outer, k, rows) for k, v in poly.items())
    return total * factor // denominator
