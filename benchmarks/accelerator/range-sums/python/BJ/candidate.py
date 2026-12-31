"""Exact sums of polynomials over triangular affine range bounds."""


def _collect(out, expr, first, word=0, factor=1):
    # Route sums into the same dictionary. Fold single factors into the
    # current monomial until both operands need a polynomial of their own.
    while type(expr) is not int:
        if expr[0] == "var":
            if expr[1] < first:
                return
            word += 1 << (4 * expr[1])
            break
        op, a, b = expr
        if op != "*":
            if op == "-" and a == b:
                return
            _collect(out, a, first, word, factor)
            if op == "-":
                factor = -factor
            expr = b
            continue
        if type(b) is int or b[0] == "var":
            a, b = b, a
        if type(a) is int:
            if not a:
                return
            factor *= a
        elif a[0] == "var":
            if a[1] < first:
                return
            word += 1 << (4 * a[1])
        else:
            left = {}
            _collect(left, a, first)
            if not left:
                return
            if a == b:
                right = left
            else:
                right = {}
                _collect(right, b, first)
            # Four bits per exponent suffice because the total degree never
            # exceeds ten, so word addition cannot carry between variables.
            for x, c in left.items():
                prefix = word + x
                weight = factor * c
                for y, v in right.items():
                    key = prefix + y
                    value = out.get(key, 0) + weight * v
                    if value:
                        out[key] = value
                    else:
                        del out[key]
            return
        expr = b
    else:
        factor *= expr
        if not factor:
            return
    value = out.get(word, 0) + factor
    if value:
        out[word] = value
    else:
        del out[word]


def _moment(p, n):
    # Factored sums of x**p for x in range(n), through p = 9.
    if not p:
        return n
    z = n * (n - 1)
    if p == 1:
        return z // 2
    if p == 2:
        return z * (2 * n - 1) // 6
    if p == 3:
        return z * z // 4
    if p == 4:
        return z * (2 * n - 1) * (3 * z - 1) // 30
    if p == 5:
        return z * z * (2 * z - 1) // 12
    if p == 6:
        return z * (2 * n - 1) * (3 * z * (z - 1) + 1) // 42
    if p == 7:
        return z * z * ((3 * z - 4) * z + 2) // 24
    if p == 8:
        return z * (2 * n - 1) * (((5 * z - 10) * z + 9) * z - 3) // 90
    return z * z * (((2 * z - 5) * z + 6) * z - 3) // 20


def _independent(poly, shift, stop, degree):
    # A constant stop needs only the numeric moments actually used.
    mask = (1 << shift) - 1
    moments = [stop] + [None] * degree
    result = {}
    for word, coeff in poly.items():
        p = word >> shift
        factor = moments[p]
        if factor is None:
            factor = moments[p] = _moment(p, stop)
        key = word & mask
        result[key] = result.get(key, 0) + coeff * factor
    return {k: c for k, c in result.items() if c}


def _dependent(poly, shift, offset, linear, degree):
    if degree == 0:
        # The summand ignores this variable. Only its multiplicity remains.
        if not offset and len(linear) == 1:
            unit, slope = linear[0]
            return {key + unit: c * slope for key, c in poly.items()}, 1
        result = {key: c * offset for key, c in poly.items()} if offset else {}
        for word, coeff in poly.items():
            for unit, factor in linear:
                key = word + unit
                result[key] = result.get(key, 0) + coeff * factor
        return {k: c for k, c in result.items() if c}, 1

    # Entry p represents F_p(t) by a denominator and (exponent, numerator)
    # pairs. F_p(0) = 0 and F_p(t+1) - F_p(t) = t**p. At least one outer
    # loop remains, so a dependent variable has exponent at most eight.
    formulas = (
        (1, ((1, 1),)),
        (2, ((2, 1), (1, -1))),
        (6, ((3, 2), (2, -3), (1, 1))),
        (4, ((4, 1), (3, -2), (2, 1))),
        (30, ((5, 6), (4, -15), (3, 10), (1, -1))),
        (12, ((6, 2), (5, -6), (4, 5), (2, -1))),
        (42, ((7, 6), (6, -21), (5, 21), (3, -7), (1, 1))),
        (24, ((8, 3), (7, -12), (6, 14), (4, -7), (2, 2))),
        (90, ((9, 10), (8, -45), (7, 60), (5, -42), (3, 20), (1, -3))),
    )
    scale = (1, 2, 6, 12, 60, 60, 420, 840, 2520)[degree]
    mask = (1 << shift) - 1

    if len(linear) == 1 and offset <= 2:
        # At t+1, add t**p. For positive p this flips just the coefficient
        # of t**p from -1/2 to +1/2. At p=0 it adds a constant instead.
        unit, slope = linear[0]
        powers = [slope ** k for k in range(degree + 2)] if slope != 1 else None
        result = {}
        for word, coeff in poly.items():
            p = word >> shift
            base = word & mask
            denom, entries = formulas[p]
            if offset == 2:
                # F_p(t+2) = F_p(t+1) + (t+1)**p.
                weight = coeff * scale
                choose = 1
                for k in range(p + 1):
                    key = base + k * unit
                    result[key] = result.get(key, 0) + weight * choose
                    choose = choose * (p - k) * slope // (k + 1)
            coeff *= scale // denom
            if offset and not p:
                result[base] = result.get(base, 0) + coeff
            for k, v in entries:
                key = base + k * unit
                if offset and k == p:
                    v = -v
                if powers is not None:
                    v *= powers[k]
                result[key] = result.get(key, 0) + coeff * v
    else:
        # Combine coefficients of the same stop power first, then use Horner
        # substitution. Every multiplication has an affine right operand.
        layers = [{} for _ in range(degree + 2)]
        for word, coeff in poly.items():
            p = word >> shift
            base = word & mask
            denom, entries = formulas[p]
            coeff *= scale // denom
            for k, value in entries:
                layer = layers[k]
                layer[base] = layer.get(base, 0) + coeff * value
        if offset:
            linear.append((0, offset))
        result = layers.pop()
        while layers:
            acc = layers.pop()
            for word, coeff in result.items():
                if coeff:
                    for unit, factor in linear:
                        key = word + unit
                        acc[key] = acc.get(key, 0) + coeff * factor
            result = acc
    return {k: c for k, c in result.items() if c}, scale


def solve(bounds, expr):
    d = len(bounds)
    if expr == 0:
        return 0
    # A singleton prefix fixes its variables at zero. The next stop is
    # then precisely the next constant, even with dependent bounds.
    first = 0
    while first < d and bounds[first][0] <= 1:
        if not bounds[first][0]:
            return 0
        first += 1
    if first == d - 1:
        n = bounds[first][0]
        if type(expr) is int:
            return n * expr
        if expr[0] == "var":
            return n * (n - 1) // 2 if expr[1] == first else 0
    elif first == d - 2 and type(expr) is int:
        n = bounds[first][0]
        row = bounds[-1]
        return expr * (n * row[0] + row[first + 1] * (n * (n - 1) // 2))

    poly = {}
    _collect(poly, expr, first)
    if not poly:
        return 0
    if first == d:
        return poly[0]
    n = bounds[first][0]
    multiplier = divisor = 1
    for i in range(d - 1, first, -1):
        row = bounds[i]
        shift = 4 * i
        degree = max(poly) >> shift
        linear = [(1 << (4 * j), row[j + 1]) for j in range(first, i) if row[j + 1]]
        if linear:
            poly, scale = _dependent(poly, shift, row[0], linear, degree)
            divisor *= scale
        elif not row[0]:
            return 0
        elif not degree:
            multiplier *= row[0]
        else:
            poly = _independent(poly, shift, row[0], degree)
        if not poly:
            return 0

    shift = 4 * first
    total = sum(c * _moment(key >> shift, n) for key, c in poly.items())
    return multiplier * total // divisor
