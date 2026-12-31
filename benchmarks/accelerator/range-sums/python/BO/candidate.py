"""Integer polynomial summation with one inner position eliminated per pass."""


# Nonzero (power, coefficient) pairs for 2520 * sum(i**r for i in range(x)).
# Only the final numeric sum can reach r = 9. The checks certify each row
# by taking one forward difference and comparing all coefficients.
_POWER = (
    ((1, 2520),),
    ((2, 1260), (1, -1260)),
    ((3, 840), (2, -1260), (1, 420)),
    ((4, 630), (3, -1260), (2, 630)),
    ((5, 504), (4, -1260), (3, 840), (1, -84)),
    ((6, 420), (5, -1260), (4, 1050), (2, -210)),
    ((7, 360), (6, -1260), (5, 1260), (3, -420), (1, 60)),
    ((8, 315), (7, -1260), (6, 1470), (4, -735), (2, 210)),
    ((9, 280), (8, -1260), (7, 1680), (5, -1176), (3, 560), (1, -84)),
)


# The same sums at x+2 have no missing powers. Store them in increasing
# power order to avoid expanding (x+1)**r separately for each monomial.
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
    """Sums of consecutive integer powers through a requested degree."""
    if degree == 0:
        return [n]
    if n == 2:
        return [2] + [1] * degree
    p = n * (n - 1)
    t = p // 2
    values = [n, t]
    if degree >= 2:
        even = t * (2*n - 1) // 3
        values.append(even)
    if degree >= 3:
        odd = t*t
        values.append(odd)
    if degree >= 4:
        values.append(even * (3*p - 1) // 5)
    if degree >= 5:
        values.append(odd * (2*p - 1) // 3)
    if degree >= 6:
        values.append(even * (3*p*(p - 1) + 1) // 7)
    if degree >= 7:
        values.append(odd * ((3*p - 4)*p + 2) // 6)
    if degree >= 8:
        values.append(even * (((5*p - 10)*p + 9)*p - 3) // 15)
    if degree >= 9:
        values.append(odd * (((2*p - 5)*p + 6)*p - 3) // 5)
    return values


def _add_product(out, left, right):
    # Keys pack exponents in four-bit fields. Total degree at most ten
    # ensures that adding exponents cannot carry into a neighbouring field.
    if len(left) < len(right):
        left, right = right, left
    for j, b in right.items():
        for i, a in left.items():
            key = i + j
            x = out.get(key, 0) + a * b
            if x:
                out[key] = x
            else:
                out.pop(key, None)


def _multiply(left, right):
    if len(right) == 1:
        step, weight = next(iter(right.items()))
        if weight == 1:
            return {i + step: a for i, a in left.items()} if step else left
        return {i + step: a * weight for i, a in left.items()}
    out = {}
    _add_product(out, left, right)
    return out


def _emit(out, expr, symbols, key=0, scale=1):
    """Collect a sum in place. Absorb single literals and variables on descent."""
    while type(expr) is tuple:
        op = expr[0]
        if op == "var":
            stride = symbols[expr[1]]
            if not stride:
                return
            key += stride
            break
        x, y = expr[1], expr[2]
        if op != "*":
            _emit(out, x, symbols, key, scale)
            if op == "-":
                scale = -scale
            expr = y
        elif type(x) is int:
            if x == 0:
                return
            scale *= x
            expr = y
        elif type(y) is int:
            if y == 0:
                return
            scale *= y
            expr = x
        elif x[0] == "var" or y[0] == "var":
            if x[0] != "var":
                x, y = y, x
            stride = symbols[x[1]]
            if not stride:
                return
            key += stride
            expr = y
        else:
            left, right = {}, {}
            _emit(left, x, symbols, key, scale)
            if left:
                _emit(right, y, symbols)
                _add_product(out, left, right)
            return
    else:
        scale *= expr
    if scale:
        result = out.get(key, 0) + scale
        if result:
            out[key] = result
        else:
            out.pop(key, None)


def _unit(poly, shift, stride, bias):
    """Substitute an earlier position with a shift of zero, one or two."""
    mask = (1 << shift) - 1
    out = {}
    for key, a in poly.items():
        r = key >> shift
        base = key & mask
        if bias == 2:
            for weight in _PLUS_TWO[r]:
                out[base] = out.get(base, 0) + a * weight
                base += stride
            continue
        # S_r(x+1) = S_r(x) + x**r. For positive r this flips one sign.
        for k, weight in _POWER[r]:
            dest = base + k * stride
            if bias and k == r:
                weight = 1260
            out[dest] = out.get(dest, 0) + a * weight
        if not r and bias:
            out[base] = out.get(base, 0) + a * 2520
    return {k: v for k, v in out.items() if v}


def _affine(poly, shift, top, stop):
    """Group by powers of the stop, then substitute it with Horner's rule."""
    mask = (1 << shift) - 1
    layers = [{} for _ in range(top + 2)]
    for key, a in poly.items():
        base = key & mask
        for k, weight in _POWER[key >> shift]:
            row = layers[k]
            row[base] = row.get(base, 0) + a * weight
    value = {}
    for k in range(top + 1, 0, -1):
        row = layers[k]
        for key, a in value.items():
            row[key] = row.get(key, 0) + a
        value = _multiply({i: a for i, a in row.items() if a}, stop)
    return value


def solve(bounds, expr):
    """Sum an integer expression over nested nonnegative affine ranges."""
    n = bounds[0][0]
    if not n or expr == 0:
        return 0
    if len(bounds) == 1:
        if type(expr) is int:
            return n * expr
        if expr[0] == "var":
            return n * (n - 1) // 2

    # The greatest indices form one feasible path by monotonicity. Drop
    # references to forced zeros but retain any conditional loop multiplicity.
    maxima = [n - 1]
    symbols = [int(n > 1)]
    stops = []
    for i in range(1, len(bounds)):
        row = bounds[i]
        c = row[0]
        high = c - 1
        stop = {0: c} if c else {}
        for j, weight in enumerate(row[1:]):
            if weight and maxima[j]:
                high += weight * maxima[j]
                stop[symbols[j]] = weight
        if high < 0:
            return 0
        maxima.append(high)
        symbols.append(1 << (4*i) if high else 0)
        stops.append(stop)

    poly = {}
    _emit(poly, expr, symbols)
    scale = denominator = 1
    for i in range(len(bounds) - 1, 0, -1):
        if not poly:
            return 0
        shift = 4*i
        top = max(poly) >> shift
        stop = stops.pop()
        bias = bounds[i][0]
        if bias and len(stop) == 1:
            if not top:
                scale *= bias
                continue
            sums = _moments(bias, top)
            mask = (1 << shift) - 1
            reduced = {}
            for key, value in poly.items():
                base = key & mask
                reduced[base] = reduced.get(base, 0) + value * sums[key >> shift]
            poly = {k: v for k, v in reduced.items() if v}
        elif not top:
            poly = _multiply(poly, stop)
        else:
            stride = next(reversed(stop))
            if bias <= 2 and len(stop) == 1 + bool(bias) and stop[stride] == 1:
                poly = _unit(poly, shift, stride, bias)
            else:
                poly = _affine(poly, shift, top, stop)
            denominator *= 2520

    if not poly:
        return 0
    root_degree = max(poly)
    if not root_degree:
        return n * poly[0] * scale // denominator
    sums = _moments(n, root_degree)
    answer = 0
    for k, c in poly.items():
        answer += c * sums[k]
    return answer * scale // denominator
