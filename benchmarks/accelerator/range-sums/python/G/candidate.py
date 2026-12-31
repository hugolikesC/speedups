"""Exact sums of polynomials over nonnegative affine range bounds."""

from math import comb, lcm


def _put(poly, key, value):
    # All callers supply nonzero increments. Drop exact cancellations.
    value += poly.get(key, 0)
    if value:
        poly[key] = value
    else:
        del poly[key]


def _expand(expr, tags):
    if type(expr) is int:
        return {0: expr} if expr else {}
    if expr[0] == "var":
        tag = tags[expr[1]]
        return {tag: 1} if tag else {}
    op, left, right = expr
    a = _expand(left, tags)
    if not a and op == "*":
        return {}
    b = _expand(right, tags)
    if op == "*":
        result = {}
        for x, c in a.items():
            for y, d in b.items():
                _put(result, x + y, c*d)
        return result
    for y, d in b.items():
        _put(a, y, d if op == "+" else -d)
    return a


def _moments(n, degree):
    # Sums of t**k on range(n). Use the first few identities directly.
    if not degree:
        return (n,)
    if n == 2:
        return (2,) + (1,) * degree
    first = n*(n-1)//2
    if degree == 1:
        return n, first
    second = first*(2*n-1)//3
    if degree == 2:
        return n, first, second
    sums = [n, first, second, first*first]
    if degree == 3:
        return sums
    # For higher powers, telescope (t+1)**(k+1) - t**(k+1).
    power = n**4
    for k in range(4, degree + 1):
        power *= n
        numerator = power - n
        for j in range(1, k):
            numerator -= comb(k+1, j) * sums[j]
        sums.append(numerator // (k+1))
    return sums


def _linear(poly, constant, variables):
    # Multiply by a nonconstant affine form. Start with a shifted copy,
    # since the first individual monomial cannot cause a collision.
    tag, weight = variables[0]
    if weight == 1:
        out = {key + tag: value for key, value in poly.items()}
    else:
        out = {key + tag: weight * value for key, value in poly.items()}
    if constant:
        for key, value in poly.items():
            _put(out, key, constant * value)
    for tag, weight in variables[1:]:
        for key, value in poly.items():
            _put(out, key + tag, weight * value)
    return out


def _dependent(poly, shift, degree, constant, variables, last):
    if not degree:
        return _linear(poly, constant, variables), 1
    mask = (1 << shift) - 1
    if degree == 1 or last == 1:
        # For t in {0,1}, every positive power equals t. Sum the affine
        # polynomial c + v*t as N * (2*c + (N-1)*v) / 2.
        linear = {}
        for key, value in poly.items():
            if key > mask:
                _put(linear, key & mask, value)
        inner = _linear(linear, constant - 1, variables)
        for key, value in poly.items():
            if key <= mask:
                _put(inner, key, 2*value)
        return _linear(inner, constant, variables), 2

    groups = [{} for _ in range(degree + 1)]
    for key, value in poly.items():
        groups[key >> shift][key & mask] = value

    # Synthetic division at 0, 1, 2 and successive integer knots gives
    # falling-factorial coefficients. Later divisions leave earlier ones fixed.
    for knot in range(1, min(degree, last + 1)):
        for k in range(degree - 1, knot - 1, -1):
            target = groups[k]
            for key, value in groups[k+1].items():
                _put(target, key, knot * value)

    # The k-th falling factorial sums to N(N-1)...(N-k)/(k+1).
    # When k exceeds every feasible index, this vanishes at every prefix.
    degree = min(degree, last)
    scale = lcm(*range(1, degree + 2))
    result = {}
    for k in range(degree, -1, -1):
        weight = scale // (k+1)
        for key, value in groups[k].items():
            _put(result, key, weight * value)
        if result:
            result = _linear(result, constant - k, variables)
    return result, scale


def solve(bounds, expr):
    """Sum exactly with work bounded by the expression and the loop depth."""
    if not bounds[0][0] or expr == 0:
        return 0
    if len(bounds) == 1:
        stop = bounds[0][0]
        if type(expr) is int:
            return stop * expr
        if expr[0] == "var":
            return stop*(stop-1)//2

    # Nonnegative slopes make the all-largest prefix attainable. A position
    # with maximum zero can be substituted even when its range may be empty.
    last = []
    tags = []
    for i, row in enumerate(bounds):
        stop = row[0]
        for j, slope in enumerate(row[1:]):
            stop += slope * last[j]
        if not stop:
            return 0
        last.append(stop - 1)
        # Four bits per exponent suffice because total degree never exceeds ten.
        tags.append(1 << (4*i) if stop > 1 else 0)

    poly = _expand(expr, tags)
    if not poly:
        return 0
    factor = denominator = 1
    for i in range(len(bounds) - 1, 0, -1):
        row = bounds[i]
        constant = row[0]
        variables = [(tags[j], slope) for j, slope in enumerate(row[1:])
                     if slope and tags[j]]
        shift = 4*i
        degree = max(poly) >> shift
        if variables:
            poly, scale = _dependent(poly, shift, degree, constant, variables, last[i])
            denominator *= scale
        elif not degree:
            factor *= constant
        else:
            sums = _moments(constant, degree)
            mask = (1 << shift) - 1
            out = {}
            for key, value in poly.items():
                _put(out, key & mask, value * sums[key >> shift])
            poly = out
        if not poly:
            return 0

    sums = _moments(bounds[0][0], max(poly))
    numerator = sum(value * sums[power] for power, value in poly.items())
    return factor * numerator // denominator
