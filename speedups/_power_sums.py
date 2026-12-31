"""Exact summation of integer polynomials on nested affine ranges."""

from operator import mul


# Row p gives 2520 * sum(j**p for j in range(x)), in ascending powers
# from x**1. The zero constant is omitted. 2520 is lcm(1, ..., 10).
# At any dependent range at least two variables remain, so p <= 8.
_SCALE = 2520
_SUMS = (
    (2520,),
    (-1260, 1260),
    (420, -1260, 840),
    (0, 630, -1260, 630),
    (-84, 0, 840, -1260, 504),
    (0, -210, 0, 1050, -1260, 420),
    (60, 0, -420, 0, 1260, -1260, 360),
    (0, 210, 0, -735, 0, 1470, -1260, 315),
    (-84, 0, 560, 0, -1176, 0, 1680, -1260, 280),
)

# For a stop of x+2, add x**p + (x+1)**p before scaling. Include x**0.
_PLUS_TWO = (
    (5040, 2520),
    (2520, 3780, 1260),
    (2520, 5460, 3780, 840),
    (2520, 7560, 8190, 3780, 630),
    (2520, 9996, 15120, 10920, 3780, 504),
    (2520, 12600, 24990, 25200, 13650, 3780, 420),
    (2520, 15180, 37800, 49980, 37800, 16380, 3780, 360),
    (2520, 17640, 53130, 88200, 87465, 52920, 19110, 3780, 315),
    (2520, 20076, 70560, 141680, 176400, 139944, 70560, 21840, 3780, 280),
)


def _moments(n, degree):
    """Unscaled sums through degree nine for an integer stop."""
    if not degree:
        return (n,)
    u = n * (n - 1)
    a = u // 2
    if degree == 1:
        return n, a
    b = a * (2*n - 1) // 3
    if degree == 2:
        return n, a, b
    c = a * a
    values = [n, a, b, c]
    if degree >= 4:
        values.append(b * (3*u - 1) // 5)
    if degree >= 5:
        values.append(c * (2*u - 1) // 3)
    if degree >= 6:
        values.append(b * ((3*u - 3)*u + 1) // 7)
    if degree >= 7:
        values.append(c * ((3*u - 4)*u + 2) // 6)
    if degree >= 8:
        values.append(b * (((5*u - 10)*u + 9)*u - 3) // 15)
    if degree >= 9:
        values.append(c * (((2*u - 5)*u + 6)*u - 3) // 5)
    return values


def _collect(expr, tag, weight, result):
    """Accumulate signed terms. Four bits store each variable's exponent."""
    while type(expr) is not int:
        if expr[0] == "var":
            tag += 1 << (4 * expr[1])
            break
        op, left, right = expr
        if op != "*":
            if op == "-" and left == right:
                return
            _collect(left, tag, weight, result)
            if op == "-":
                weight = -weight
            expr = right
        elif type(left) is int:
            weight *= left
            expr = right
        elif type(right) is int:
            weight *= right
            expr = left
        elif left[0] == "var":
            tag += 1 << (4 * left[1])
            expr = right
        elif right[0] == "var":
            tag += 1 << (4 * right[1])
            expr = left
        else:
            # A genuine product of two compound expressions.
            a = {}
            _collect(left, 0, 1, a)
            if not a:
                return
            if left == right:
                b = a
            else:
                b = {}
                _collect(right, 0, 1, b)
            for j, v in a.items():
                if v:
                    scale = weight * v
                    for k, w in b.items():
                        key = tag + j + k
                        result[key] = result.get(key, 0) + scale * w
            return
        if not weight:
            return
    else:
        weight *= expr
    if weight:
        result[tag] = result.get(tag, 0) + weight


def _unit(terms, shift, unit, offset):
    """Substitute an earlier variable with offset 0, 1 or 2 directly."""
    mask = (1 << shift) - 1
    rows = _PLUS_TWO if offset == 2 else _SUMS
    out = {}
    get = out.get
    for key, c in terms.items():
        if not c:
            continue
        p = key >> shift
        base = key & mask
        if offset == 1:
            last = base + unit * p
            out[last] = get(last, 0) + c * _SCALE
        if offset != 2:
            base += unit
        for factor in rows[p]:
            if factor:
                out[base] = get(base, 0) + c * factor
            base += unit
    return out


def _pair(terms, stop, offset):
    """Combine the last two loops in ten slots, with no output dictionary."""
    rows = _PLUS_TWO if offset == 2 else _SUMS
    coefficients = [0] * 10
    degree = 0
    for key, c in terms.items():
        if not c:
            continue
        p = key >> 4
        base = key & 15
        end = base + p
        if end >= degree:
            degree = end + 1
        if offset == 1:
            coefficients[end] += c * _SCALE
        if offset != 2:
            base += 1
        for factor in rows[p]:
            coefficients[base] += c * factor
            base += 1
    return sum(map(mul, coefficients, _moments(stop, degree)))


def _rectangle(terms, width, height):
    """A separable pair of ranges needs only the two moment vectors."""
    if not height:
        return 0
    u = _moments(width, max(key & 15 for key in terms))
    v = _moments(height, max(terms) >> 4)
    total = 0
    for key, weight in terms.items():
        total += weight * u[key & 15] * v[key >> 4]
    return total


def _affine(terms, shift, degree, linear):
    """Group coefficients by stop power, then substitute via Horner's rule."""
    if degree:
        levels = [{} for _ in range(degree + 2)]
        mask = (1 << shift) - 1
        for key, c in terms.items():
            if c:
                base = key & mask
                for h, factor in enumerate(_SUMS[key >> shift], 1):
                    if factor:
                        plane = levels[h]
                        plane[base] = plane.get(base, 0) + c * factor
    else:
        # A constant in this position just gains the range length.
        levels = [{}, terms]
    for h in range(degree + 1, 0, -1):
        dest = levels[h - 1]
        get = dest.get
        for tag, value in levels[h].items():
            if value:
                for unit, slope in linear:
                    key = tag + unit
                    dest[key] = get(key, 0) + value * slope
    return levels[0]


def _solve(bounds, expr):
    """Return the exact scalar sum without iterating over the index space."""
    n = bounds[0][0]
    if not n or expr == 0:
        return 0
    depth = len(bounds)
    fixed = 0
    if n == 1:
        # An initial run of singleton loops fixes all its indices at zero.
        while fixed < depth and bounds[fixed][0] == 1:
            fixed += 1
        if fixed < depth and bounds[fixed][0] == 0:
            return 0
    terms = {}
    _collect(expr, 0, 1, terms)
    if fixed:
        if fixed == depth:
            return terms.get(0, 0)
        skip = 4 * fixed
        mask = (1 << skip) - 1
        terms = {key >> skip: c for key, c in terms.items() if not (key & mask)}
        bounds = tuple((row[0],) + row[fixed + 1:] for row in bounds[fixed:])
        depth -= fixed
        n = bounds[0][0]
    denominator = multiplier = 1
    for i in range(depth - 1, 0, -1):
        if not terms:
            return 0
        row = bounds[i]
        constant = row[0]
        if i == 1:
            if not row[1]:
                return _rectangle(terms, n, constant) * multiplier // denominator
            if row[1] == 1 and constant <= 2:
                return _pair(terms, n, constant) * multiplier // (denominator * _SCALE)
        shift = 4 * i
        degree = max(terms) >> shift
        linear = [(1 << (4*j), v) for j, v in enumerate(row[1:]) if v]
        if not linear:
            if not constant:
                return 0
            if not degree:
                multiplier *= constant
                continue
            if constant == 1:
                terms = {tag: v for tag, v in terms.items() if tag < (1 << shift)}
                continue
            sums = _moments(constant, degree)
            mask = (1 << shift) - 1
            out = {}
            for key, value in terms.items():
                base = key & mask
                out[base] = out.get(base, 0) + value * sums[key >> shift]
            terms = out
        else:
            if not degree and not constant and len(linear) == 1:
                unit, slope = linear[0]
                multiplier *= slope
                terms = {tag + unit: v for tag, v in terms.items() if v}
                continue
            if degree:
                denominator *= _SCALE
            if degree and len(linear) == 1 and linear[0][1] == 1 and constant <= 2:
                terms = _unit(terms, shift, linear[0][0], constant)
            else:
                if constant:
                    linear.append((0, constant))
                terms = _affine(terms, shift, degree, linear)
    if not terms:
        return 0
    sums = _moments(n, max(terms))
    total = 0
    for k, value in terms.items():
        total += value * sums[k]
    return total * multiplier // denominator
