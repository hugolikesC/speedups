"""Exact sums of polynomials over nested, nonnegative affine ranges."""


# Row p lists (exponent, coefficient) for 2520 times sum(i**p for i in
# range(x)). Only the outermost loop can reach power nine.
_SUMS = (
    ((1, 2520),),
    ((1, -1260), (2, 1260)),
    ((1, 420), (2, -1260), (3, 840)),
    ((2, 630), (3, -1260), (4, 630)),
    ((1, -84), (3, 840), (4, -1260), (5, 504)),
    ((2, -210), (4, 1050), (5, -1260), (6, 420)),
    ((1, 60), (3, -420), (5, 1260), (6, -1260), (7, 360)),
    ((2, 210), (4, -735), (6, 1470), (7, -1260), (8, 315)),
    ((1, -84), (3, 560), (5, -1176), (7, 1680), (8, -1260), (9, 280)),
)


def _moment(n, p):
    """Sum the p-th powers below n, factored around n * (n - 1)."""
    if p == 0:
        return n
    t = n * (n - 1)
    if p == 1:
        return t // 2
    if p == 2:
        return t * (2 * n - 1) // 6
    if p == 3:
        return t * t // 4
    if p == 4:
        return t * (2 * n - 1) * (3 * t - 1) // 30
    if p == 5:
        return t * t * (2 * t - 1) // 12
    if p == 6:
        return t * (2 * n - 1) * ((3 * t - 3) * t + 1) // 42
    if p == 7:
        return t * t * ((3 * t - 4) * t + 2) // 24
    if p == 8:
        return t * (2 * n - 1) * (((5 * t - 10) * t + 9) * t - 3) // 90
    return t * t * (((2 * t - 5) * t + 6) * t - 3) // 20


def _origin(expr):
    """Evaluate at the only point of a singleton nest."""
    if type(expr) is int:
        return expr
    op = expr[0]
    if op == "var":
        return 0
    a = _origin(expr[1])
    if op == "*":
        return a * _origin(expr[2]) if a else 0
    b = _origin(expr[2])
    return a + b if op == "+" else a - b


def _expand(expr, depth):
    # The innermost variable occupies the low four bits of each key.
    if type(expr) is int:
        return {0: expr} if expr else {}
    op = expr[0]
    if op == "var":
        return {1 << (4 * (depth - 1 - expr[1])): 1}
    left = _expand(expr[1], depth)
    if op == "*" and not left:
        return {}
    right = _expand(expr[2], depth)
    if op != "*":
        for key, value in right.items():
            value = left.get(key, 0) + (value if op == "+" else -value)
            if value:
                left[key] = value
            else:
                del left[key]
        return left
    if not right:
        return {}
    if len(right) < len(left):
        left, right = right, left
    if len(left) == 1:
        (a, c), = left.items()
        return {a + b: c * v for b, v in right.items()}
    product = {}
    for a, c in left.items():
        for b, v in right.items():
            key = a + b
            product[key] = product.get(key, 0) + c * v
    return {key: c for key, c in product.items() if c}


def _fixed(poly, n):
    totals = {}
    moments = {0: n}
    for key, c in poly.items():
        p = key & 15
        if p not in moments:
            moments[p] = _moment(n, p)
        outer = key >> 4
        totals[outer] = totals.get(outer, 0) + c * moments[p]
    return totals


def _unit(poly, stride, offset):
    """Substitute a single outer variable, then add up to two endpoints."""
    totals = {}
    for key, c in poly.items():
        p = key & 15
        outer = key >> 4
        if not p:
            scaled = c * 2520
            dest = outer + stride
            totals[dest] = totals.get(dest, 0) + scaled
            if offset:
                totals[outer] = totals.get(outer, 0) + offset * scaled
            continue
        for power, weight in _SUMS[p]:
            dest = outer + power * stride
            totals[dest] = totals.get(dest, 0) + c * weight
        if offset:
            dest = outer + p * stride
            scaled = c * 2520
            totals[dest] = totals.get(dest, 0) + scaled
            if offset == 2:
                # The second endpoint contributes (x + 1)**p.
                dest = outer
                for j in range(p + 1):
                    totals[dest] = totals.get(dest, 0) + scaled
                    scaled = scaled * (p - j) // (j + 1)
                    dest += stride
    return totals


def _affine(poly, terms):
    """Combine equal powers of the stop before substituting it by Horner."""
    groups = [{} for _ in range(2 + max(key & 15 for key in poly))]
    for key, c in poly.items():
        outer = key >> 4
        for power, weight in _SUMS[key & 15]:
            group = groups[power]
            group[outer] = group.get(outer, 0) + c * weight
    current = groups.pop()
    for group in reversed(groups):
        for key, c in current.items():
            if c:
                for stride, weight in terms:
                    dest = key + stride
                    group[dest] = group.get(dest, 0) + c * weight
        current = group
    return current


def solve(bounds, expr):
    n = bounds[0][0]
    if not n or expr == 0:
        return 0
    depth = len(bounds)
    if depth == 1:
        if type(expr) is int:
            return n * expr
        if expr[0] == "var":
            return n * (n - 1) // 2
    if n == 1:
        for row in bounds[1:]:
            if row[0] == 0:
                return 0
            if row[0] != 1:
                break
        else:
            return _origin(expr)

    poly = _expand(expr, depth)
    denominator = 1
    for i in range(depth - 1, 0, -1):
        if not poly:
            return 0
        row = bounds[i]
        offset = row[0]
        weights = row[1:]
        slope_sum = sum(weights)
        if not slope_sum:
            if not offset:
                return 0
            poly = _fixed(poly, offset)
            continue
        if slope_sum == 1 and offset <= 2:
            stride = 1 << (4 * (i - 1 - weights.index(1)))
            poly = _unit(poly, stride, offset)
        else:
            terms = [(1 << (4 * j), a) for j, a in enumerate(reversed(weights)) if a]
            if offset:
                terms.append((0, offset))
            poly = _affine(poly, terms)
        denominator *= 2520

    total = 0
    for p, c in poly.items():
        if c:
            total += c * _moment(n, p)
    return total // denominator
