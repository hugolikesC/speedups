"""Exact summation over nested nonnegative affine ranges."""


def _collect(expr, units, out, key=0, factor=1):
    """Accumulate a polynomial multiplied by one signed monomial."""
    if type(expr) is int:
        factor *= expr
    elif expr[0] == 'var':
        unit = units[expr[1]]
        if not unit:
            return
        key += unit
    else:
        op, a, b = expr
        if op != '*':
            if op == '-' and a == b:
                return
            _collect(a, units, out, key, factor)
            _collect(b, units, out, key, factor if op == '+' else -factor)
            return
        # Push a literal or variable into the multiplier without building
        # another pair of dictionaries. Four bits hold each exponent.
        if type(a) is int:
            if a:
                _collect(b, units, out, key, factor*a)
            return
        if type(b) is int:
            if b:
                _collect(a, units, out, key, factor*b)
            return
        if a[0] == 'var':
            unit = units[a[1]]
            if unit:
                _collect(b, units, out, key+unit, factor)
            return
        if b[0] == 'var':
            unit = units[b[1]]
            if unit:
                _collect(a, units, out, key+unit, factor)
            return
        left = {}
        _collect(a, units, left)
        if not left:
            return
        if a == b:
            right = left
        else:
            right = {}
            _collect(b, units, right)
        for k, v in left.items():
            base = k + key
            weight = v * factor
            for j, w in right.items():
                pos = base + j
                total = out.get(pos, 0) + weight * w
                if total:
                    out[pos] = total
                else:
                    del out[pos]
        return
    if factor:
        total = out.get(key, 0) + factor
        if total:
            out[key] = total
        else:
            del out[key]


def _moment(n, e):
    """Sum x**e for x in range(n), factored using u = n(n-1)."""
    if not e:
        return n
    if n <= 1:
        return 0
    if n == 2:
        return 1
    u = n * (n - 1)
    if e == 1:
        return u // 2
    if e == 2:
        return u * (2*n - 1) // 6
    if e == 3:
        return u*u // 4
    if e == 4:
        return u * (2*n - 1) * (3*u - 1) // 30
    if e == 5:
        return u*u * (2*u - 1) // 12
    if e == 6:
        return u * (2*n - 1) * ((3*u - 3)*u + 1) // 42
    if e == 7:
        return u*u * ((3*u - 4)*u + 2) // 24
    if e == 8:
        return u * (2*n - 1) * (((5*u - 10)*u + 9)*u - 3) // 90
    return u*u * (((2*u - 5)*u + 6)*u - 3) // 20


def _terms(e):
    # Nonzero (power, coefficient) pairs for 2520 times each power sum.
    return (
        ((1, 2520),),
        ((1, -1260), (2, 1260)),
        ((1, 420), (2, -1260), (3, 840)),
        ((2, 630), (3, -1260), (4, 630)),
        ((1, -84), (3, 840), (4, -1260), (5, 504)),
        ((2, -210), (4, 1050), (5, -1260), (6, 420)),
        ((1, 60), (3, -420), (5, 1260), (6, -1260), (7, 360)),
        ((2, 210), (4, -735), (6, 1470), (7, -1260), (8, 315)),
        ((1, -84), (3, 560), (5, -1176), (7, 1680), (8, -1260), (9, 280)),
        ((2, -378), (4, 1260), (6, -1764), (8, 1890), (9, -1260), (10, 252)),
    )[e]


def _shift(e, c, a):
    """Expand a scaled power sum at c + a*x."""
    if not c:
        terms = _terms(e)
        if a == 1:
            return terms
        return tuple((j, v * a**j) for j, v in terms)
    if not e:
        return ((0, 2520*c), (1, 2520*a))
    if e == 1:
        if c == 1:
            return ((1, 1260*a), (2, 1260*a*a))
        return ((0, 1260*c*(c-1)), (1, 1260*a*(2*c-1)), (2, 1260*a*a))
    if e == 2:
        u = c * (c-1)
        return ((0, 420*u*(2*c-1)), (1, 420*a*(6*u+1)),
                (2, 1260*a*a*(2*c-1)), (3, 840*a*a*a))
    if c == 1:
        # S_e(t+1) = S_e(t) + t**e, changing only the next-to-leading term.
        return tuple((j, (-v if j == e else v) * a**j) for j, v in _terms(e))
    coeff = [0] * (e + 2)
    for j, v in _terms(e):
        coeff[j] = v
    # Horner translation. Each pass changes one factor t into t + c.
    for start in range(e, -1, -1):
        for j in range(start, e + 1):
            coeff[j] += c * coeff[j + 1]
    return tuple((j, v * a**j) for j, v in enumerate(coeff) if v)


def _fixed(poly, shift, n):
    values = {0: n}
    mask = (1 << shift) - 1
    result = {}
    for k, v in poly.items():
        e = k >> shift
        if e not in values:
            values[e] = _moment(n, e)
        key = k & mask
        result[key] = result.get(key, 0) + v * values[e]
    return {k: v for k, v in result.items() if v}


def _one_parent(poly, shift, c, unit, slope):
    expansions = {}
    mask = (1 << shift) - 1
    result = {}
    for k, v in poly.items():
        e = k >> shift
        if e not in expansions:
            expansions[e] = _shift(e, c, slope)
        base = k & mask
        for j, w in expansions[e]:
            key = base + j * unit
            result[key] = result.get(key, 0) + v * w
    return {k: v for k, v in result.items() if v}


def _add_product(out, poly, c, parents):
    # Add the product of a polynomial and a sparse affine bound to out.
    if c:
        for k, v in poly.items():
            out[k] = out.get(k, 0) + c * v
    for unit, slope in parents:
        for k, v in poly.items():
            key = k + unit
            out[key] = out.get(key, 0) + slope * v
    return out


def _many_parents(poly, shift, c, parents, degree):
    # Group all terms by power of the stop, then substitute it only once.
    layers = [{} for _ in range(degree + 2)]
    mask = (1 << shift) - 1
    for k, v in poly.items():
        base = k & mask
        for j, w in _terms(k >> shift):
            row = layers[j]
            row[base] = row.get(base, 0) + v * w
    current = layers.pop()
    while layers:
        current = _add_product(layers.pop(), current, c, parents)
    return {k: v for k, v in current.items() if v}


def solve(bounds, expr):
    """Sum expr over all positions admitted by bounds."""
    n = bounds[0][0]
    if not n or expr == 0:
        return 0
    d = len(bounds)
    if d == 1:
        if type(expr) is int:
            return n * expr
        if expr[0] == 'var':
            return n * (n - 1) // 2

    units = [1, 16, 256, 4096, 65536]
    if n == 1:
        units[0] = 0
    plan = []
    independent = True
    for i in range(1, d):
        row = bounds[i]
        c = row[0]
        parents = [(units[j], row[j+1]) for j in range(i) if row[j+1] and units[j]]
        if parents:
            independent = False
        else:
            if not c:
                return 0
            if c == 1:
                units[i] = 0
        plan.append((4*i, c, parents))

    poly = {}
    _collect(expr, units, poly)
    if independent and len(poly) == 1:
        # A single product on a box separates into numeric moments.
        k, v = next(iter(poly.items()))
        for row in bounds:
            v *= _moment(row[0], k & 15)
            k >>= 4
        return v
    scale = divisor = 1
    for shift, c, parents in reversed(plan):
        if not poly:
            return 0
        degree = max(poly) >> shift
        if not parents:
            if not degree:
                scale *= c
            else:
                poly = _fixed(poly, shift, c)
        elif not degree:
            # All copies agree, including a prefix with zero copies.
            if not c and len(parents) == 1:
                unit, slope = parents[0]
                scale *= slope
                poly = {k + unit: v for k, v in poly.items()}
            else:
                poly = _add_product({}, poly, c, parents)
        else:
            if len(parents) == 1:
                unit, slope = parents[0]
                poly = _one_parent(poly, shift, c, unit, slope)
            else:
                poly = _many_parents(poly, shift, c, parents, degree)
            divisor *= 2520

    total = 0
    for e, v in poly.items():
        total += v * _moment(n, e)
    return total * scale // divisor
