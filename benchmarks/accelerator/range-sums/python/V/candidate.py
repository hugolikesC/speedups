"""Exact scalar sums over nested ranges with nonnegative affine stops."""


def _rules():
    # Entry e gives D and (power, coefficient) pairs for a polynomial P.
    # P(0) = 0 and P(t+1) - P(t) = D*t**e. The checker proves both identities.
    return (
        (1, ((1, 1),)),
        (2, ((2, 1), (1, -1))),
        (6, ((3, 2), (2, -3), (1, 1))),
        (4, ((4, 1), (3, -2), (2, 1))),
        (30, ((5, 6), (4, -15), (3, 10), (1, -1))),
        (12, ((6, 2), (5, -6), (4, 5), (2, -1))),
        (42, ((7, 6), (6, -21), (5, 21), (3, -7), (1, 1))),
        (24, ((8, 3), (7, -12), (6, 14), (4, -7), (2, 2))),
        (90, ((9, 10), (8, -45), (7, 60), (5, -42), (3, 20), (1, -3))),
        (20, ((10, 2), (9, -10), (8, 15), (6, -14), (4, 10), (2, -3))),
    )


def _expand(expr, fixed):
    # Four bits per exponent suffice because degree plus loop depth is at
    # most ten. Monomial multiplication is then ordinary key addition.
    if type(expr) is int:
        return {0: expr} if expr else {}
    if expr[0] == "var":
        i = expr[1]
        return {} if fixed & (1 << i) else {1 << (4 * i): 1}
    op, left, right = expr
    if op == "-" and left == right:
        return {}
    a = _expand(left, fixed)
    if op == "*" and not a:
        return {}
    if op == "+" and left is right:
        return {k: 2 * c for k, c in a.items()}
    b = a if left is right else _expand(right, fixed)
    if op == "*":
        if not b:
            return {}
        if len(a) == 1 or len(b) == 1:
            if len(a) != 1:
                a, b = b, a
            power, factor = next(iter(a.items()))
            return {power + k: factor * value for k, value in b.items()}
        out = {}
        for i, x in a.items():
            for j, y in b.items():
                out[i + j] = out.get(i + j, 0) + x * y
    else:
        if not b:
            return a
        if not a and op == "+":
            return b
        out = a
        for key, value in b.items():
            out[key] = out.get(key, 0) + (value if op == "+" else -value)
    return {k: v for k, v in out.items() if v}


def _moments(n, degree, rules, cache):
    # Share both n**k and completed power sums across equal numeric bounds.
    entry = cache.get(n)
    if entry is None:
        # This function is called only when a positive power is needed.
        square = n * n
        powers, sums = [1, n, square], [n, (square - n) // 2]
        cache[n] = powers, sums
    else:
        powers, sums = entry
    for e in range(len(sums), degree + 1):
        powers.append(powers[-1] * n)
        divisor, rule = rules[e]
        value = 0
        for j, c in rule:
            value += powers[j] * c
        sums.append(value // divisor)
    return sums


def _single(poly, shift, unit, slope, offset, degree, scale, rules):
    # For t = slope*x, S_e(t+1) = S_e(t) + t**e, including e = 0.
    # Multiplication by x**j only shifts a packed key.
    powers = [1] * (degree + 2)
    if slope != 1:
        for j in range(1, degree + 2):
            powers[j] = powers[j - 1] * slope
    mask = (1 << shift) - 1
    out = {}
    for key, value in poly.items():
        base, e = key & mask, key >> shift
        if offset:
            k = base + e * unit
            out[k] = out.get(k, 0) + value * scale * powers[e]
        divisor, rule = rules[e]
        weight = value * (scale // divisor)
        for j, c in rule:
            k = base + j * unit
            out[k] = out.get(k, 0) + weight * c * powers[j]
    return {k: v for k, v in out.items() if v}


def _affine(poly, shift, parts, offset, degree, scale, rules):
    # Collect coefficients of the *same* stop B before evaluating in B.
    # One Horner pass substitutes the affine form into all terms together.
    if not degree:
        levels = [{}, poly]
    else:
        mask = (1 << shift) - 1
        levels = [{} for _ in range(degree + 2)]
        for key, value in poly.items():
            base, e = key & mask, key >> shift
            divisor, rule = rules[e]
            weight = value * (scale // divisor)
            for j, c in rule:
                row = levels[j]
                row[base] = row.get(base, 0) + weight * c
    for j in range(degree + 1, 0, -1):
        target = levels[j - 1]
        for key, value in levels[j].items():
            if value:
                if offset:
                    target[key] = target.get(key, 0) + value * offset
                for unit, slope in parts:
                    k = key + unit
                    target[k] = target.get(k, 0) + value * slope
    return {k: v for k, v in levels[0].items() if v}


def solve(bounds, expr):
    if expr == 0 or bounds[0][0] == 0:
        return 0
    if len(bounds) == 1 and type(expr) is int:
        return bounds[0][0] * expr
    if bounds[0][0] == 1 and all(row[0] == 1 for row in bounds):
        return _expand(expr, -1).get(0, 0)

    # Nonnegative slopes make the prefix of consecutive maxima attainable.
    # A position with maximum zero can be replaced by zero wherever read.
    maxima = []
    stops = []
    fixed = 0
    for i, row in enumerate(bounds):
        top = row[0] - 1
        parts = []
        for k, slope in enumerate(row[1:]):
            if slope and maxima[k]:
                top += slope * maxima[k]
                parts.append((1 << (4 * k), slope))
        if top < 0:
            return 0
        if top == 0:
            fixed |= 1 << i
        maxima.append(top)
        stops.append((row[0], parts))

    poly = _expand(expr, fixed)
    rules = _rules()
    cache = {}
    factor = denominator = 1
    for i in range(len(bounds) - 1, -1, -1):
        if not poly:
            return 0
        shift = i * 4
        degree = max(poly) >> shift
        offset, parts = stops[i]
        if not parts:
            if not degree:
                factor *= offset
                continue
            sums = _moments(offset, degree, rules, cache)
            if not i:
                return factor * sum(c * sums[k] for k, c in poly.items()) // denominator
            mask = (1 << shift) - 1
            out = {}
            for key, value in poly.items():
                base = key & mask
                out[base] = out.get(base, 0) + value * sums[key >> shift]
            poly = {k: v for k, v in out.items() if v}
        elif not degree and len(parts) == 1 and not offset:
            # An unused loop over a*x contributes just that monomial.
            unit, slope = parts[0]
            factor *= slope
            poly = {key + unit: value for key, value in poly.items()}
        else:
            # Least common multiple of the rule denominators through degree.
            scale = (1, 2, 6, 12, 60, 60, 420, 840, 2520, 2520)[degree]
            denominator *= scale
            if len(parts) == 1 and offset <= 1:
                unit, slope = parts[0]
                poly = _single(poly, shift, unit, slope, offset, degree, scale, rules)
            else:
                poly = _affine(poly, shift, parts, offset, degree, scale, rules)
    return factor * poly.get(0, 0) // denominator
