"""Exact polynomial sums over nested, nonnegative affine ranges."""

from math import comb


# P[p](n) = sum(j**p for j in range(n)). Each pair gives an exponent and
# its coefficient in 2520 * P[p]. The scale is lcm(1, ..., 10).
_SCALE = 2520
_P = (
    ((1, 2520),),
    ((2, 1260), (1, -1260)),
    ((3, 840), (2, -1260), (1, 420)),
    ((4, 630), (3, -1260), (2, 630)),
    ((5, 504), (4, -1260), (3, 840), (1, -84)),
    ((6, 420), (5, -1260), (4, 1050), (2, -210)),
    ((7, 360), (6, -1260), (5, 1260), (3, -420), (1, 60)),
    ((8, 315), (7, -1260), (6, 1470), (4, -735), (2, 210)),
    ((9, 280), (8, -1260), (7, 1680), (5, -1176), (3, 560), (1, -84)),
    ((10, 252), (9, -1260), (8, 1890), (6, -1764), (4, 1260), (2, -378)),
)


def _expand(expr):
    # One nibble per exponent. Total degree never exceeds ten, even after
    # all summations, so integer addition multiplies the monomial keys.
    if type(expr) is int:
        return {0: expr} if expr else {}
    if expr[0] == "var":
        return {1 << (4 * expr[1]): 1}
    op, a, b = expr
    left = _expand(a)
    if op == "*" and not left:
        return {}
    right = _expand(b)
    if op == "*":
        if not right:
            return {}
        if len(left) == len(right) == 1:
            x, c = next(iter(left.items()))
            y, d = next(iter(right.items()))
            return {x + y: c * d}
        result = {}
        for x, c in left.items():
            for y, d in right.items():
                key = x + y
                result[key] = result.get(key, 0) + c * d
        return {k: v for k, v in result.items() if v}
    for key, c in right.items():
        value = left.get(key, 0) + (c if op == "+" else -c)
        if value:
            left[key] = value
        else:
            left.pop(key, None)
    return left


def _moment(n, p):
    if not p:
        return n
    if p == 1:
        return n * (n - 1) // 2
    if p == 2:
        return n * (n - 1) * (2 * n - 1) // 6
    if p == 3:
        return (n * (n - 1) // 2) ** 2
    return sum(c * n**r for r, c in _P[p]) // _SCALE


def _shifted(p, b, a):
    """Sparse coefficients of 2520 * P[p](b + a*x)."""
    if not p:
        return ((1, _SCALE * a), (0, _SCALE * b)) if b else ((1, _SCALE * a),)
    if b == 0:
        terms = _P[p]
    elif p == 1 and b == 1:
        terms = ((2, 1260), (1, 1260))
    elif p == 1:
        terms = ((2, 1260), (1, 1260 * (2 * b - 1)), (0, 1260 * b * (b - 1)))
    elif b == 1:
        # P[p](z+1) = P[p](z) + z**p.
        terms = tuple((r, -c if r == p else c) for r, c in _P[p])
    elif b == 2:
        # The second extra point contributes (z+1)**p.
        coeff = [_SCALE * comb(p, j) for j in range(p + 1)] + [0]
        coeff[p] += _SCALE
        for r, c in _P[p]:
            coeff[r] += c
        terms = tuple((r, c) for r, c in enumerate(coeff) if c)
    else:
        coeff = [0] * (p + 2)
        for r, c in _P[p]:
            for j in range(r + 1):
                coeff[j] += c * comb(r, j) * b**(r - j)
        terms = tuple((r, c) for r, c in enumerate(coeff) if c)
    if a == 1:
        return terms
    return tuple((r, c * a**r) for r, c in terms)


def _add_linear(target, source, terms):
    """Add source times a sparse affine bound, without building its powers."""
    for offset, weight in terms:
        if weight == 1:
            for k, c in source.items():
                key = k + offset
                target[key] = target.get(key, 0) + c
        else:
            for k, c in source.items():
                key = k + offset
                target[key] = target.get(key, 0) + c * weight


def _mixed(poly, shift, mask, terms, degree):
    # Collect coefficients of like powers of the stop, then substitute
    # the entire affine form once by Horner's rule.
    layers = [{} for _ in range(degree + 2)]
    for key, c in poly.items():
        outer = key & mask
        for r, factor in _P[key >> shift]:
            layer = layers[r]
            layer[outer] = layer.get(outer, 0) + c * factor
    for r in range(degree + 1, 0, -1):
        _add_linear(layers[r - 1], layers[r], terms)
    return layers[0]


def _origin(expr):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return 0
    op, a, b = expr
    x = _origin(a)
    if op == "*":
        return x * _origin(b) if x else 0
    return x + _origin(b) if op == "+" else x - _origin(b)


def solve(bounds, expr):
    """Return the sum of expr over all positions admitted by bounds."""
    n = bounds[0][0]
    if not n:
        return 0
    if n == 1:
        # The prefix stays at the origin until a stop exceeds one.
        for row in bounds[1:]:
            if not row[0]:
                return 0
            if row[0] > 1:
                break
        else:
            return _origin(expr)
    if len(bounds) == 1:
        if type(expr) is int:
            return expr * n
        if expr[0] == "var":
            return n * (n - 1) // 2
    poly = _expand(expr)
    if not poly:
        return 0
    multiplier = denominator = 1
    transforms = {}
    moments = {}
    for i in range(len(bounds) - 1, 0, -1):
        row = bounds[i]
        b = row[0]
        shift = 4 * i
        mask = (1 << shift) - 1
        degree = max(poly) >> shift
        result = {}
        if not any(row[1:]):
            if not b:
                return 0
            if not degree:
                # This multiplicity can stay outside all remaining sums.
                multiplier *= b
                continue
            powers = moments.setdefault(b, {0: b})
            for key, c in poly.items():
                p = key >> shift
                if p not in powers:
                    powers[p] = _moment(b, p)
                outer = key & mask
                result[outer] = result.get(outer, 0) + c * powers[p]
        else:
            slopes = [(1 << (4 * k), a) for k, a in enumerate(row[1:]) if a]
            if not degree:
                if b:
                    slopes.append((0, b))
                _add_linear(result, poly, slopes)
            elif len(slopes) == 1:
                delta, a = slopes[0]
                rules = transforms.setdefault((b, a), {})
                for key, c in poly.items():
                    p, outer = key >> shift, key & mask
                    if p not in rules:
                        rules[p] = _shifted(p, b, a)
                    for r, factor in rules[p]:
                        dest = outer + delta * r
                        result[dest] = result.get(dest, 0) + c * factor
                denominator *= _SCALE
            else:
                if b:
                    slopes.append((0, b))
                result = _mixed(poly, shift, mask, slopes, degree)
                denominator *= _SCALE
        poly = {k: c for k, c in result.items() if c}
        if not poly:
            return 0

    known = moments.get(n, {})
    answer = 0
    for p, c in poly.items():
        value = known.get(p)
        answer += c * (_moment(n, p) if value is None else value)
    return (multiplier * answer) // denominator
