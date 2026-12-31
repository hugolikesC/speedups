"""Sum conditional integer polynomials on a half-open interval."""

from math import isqrt


def _choices(node, lo, hi):
    """Yield exclusive ends and selected children, omitting empty runs."""
    _, op, a, b, c, yes, no = node
    # Reduce to equality or a lower comparison. Negating a descending
    # rule also exchanges strict and inclusive tests after taking complements.
    equal = op in ("==", "!=")
    strict = op in ("<", ">=")
    if op in (">", ">=", "!="):
        yes, no = no, yes
    if a < 0 or (a == 0 and b < 0):
        a, b, c = -a, -b, -c
        if not equal:
            yes, no = no, yes
            strict = not strict
    if strict:
        c += 1  # p < 0 exactly when p + 1 <= 0 on integers

    if a:
        # The normalized test is (2ax+b)^2 <= D or (2ax+b)^2 == D.
        disc = b * b - 4 * a * c
        if disc < 0:
            yield hi, no
            return
        radius = isqrt(disc)
        divisor = 2 * a
        if equal:
            if radius * radius != disc:
                yield hi, no
                return
            numerators = (-b - radius, -b + radius)
        else:
            start = max(lo, -((b + radius) // divisor))
            end = min(hi, (radius - b) // divisor + 1)
    elif b:
        if equal:
            numerators, divisor = (-c,), b
        else:
            start, end = lo, min(hi, (-c) // b + 1)
    else:
        hit = c == 0 if equal else c <= 0
        yield hi, yes if hit else no
        return

    if equal:
        for numerator in numerators:
            root, remainder = divmod(numerator, divisor)
            if remainder == 0 and lo <= root < hi:
                if lo < root:
                    yield root, no
                yield root + 1, yes
                lo = root + 1  # also skips a repeated root
        if lo < hi:
            yield hi, no
    elif start < end:
        if lo < start:
            yield start, no
        yield end, yes
        if end < hi:
            yield hi, no
    else:
        yield hi, no


def _combine(op, left, right):
    """Coefficient tuples run from the constant through the leading term."""
    if op == "*":
        if len(left) > len(right):
            left, right = right, left
        if len(left) == 1:
            factor = left[0]
            if factor == 0:
                return left
            if factor == 1:
                return right
            return tuple(factor * v for v in right)
        if left == (0, 1):
            return (0,) + right
        if right == (0, 1):
            return (0,) + left
        values = [0] * (len(left) + len(right) - 1)
        for i, x in enumerate(left):
            if x:
                for j, y in enumerate(right):
                    values[i + j] += x * y
        return tuple(values)

    values = list(left)
    if len(right) > len(values):
        values.extend([0] * (len(right) - len(values)))
    if op == "+":
        for i, v in enumerate(right):
            values[i] += v
    else:
        for i, v in enumerate(right):
            values[i] -= v
    while len(values) > 1 and not values[-1]:
        values.pop()
    return tuple(values)


def _push(out, end, poly):
    if out and out[-1][1] == poly:
        out[-1] = (end, poly)
    else:
        out.append((end, poly))


def _pieces(node, lo, hi, out):
    if type(node) is int:
        _push(out, hi, (node,))
    elif node == "x":
        _push(out, hi, (0, 1))
    elif node[0] == "if":
        for end, child in _choices(node, lo, hi):
            _pieces(child, lo, end, out)
            lo = end
    else:
        op, a, b = node
        left = []
        _pieces(a, lo, hi, left)
        if op == "*" and len(left) == 1 and left[0][1] == (0,):
            _push(out, hi, (0,))
            return
        right = []
        _pieces(b, lo, hi, right)
        # Refine both ordered partitions together, never their Cartesian product.
        i = j = 0
        while True:
            x, p = left[i]
            y, q = right[j]
            end = x if x < y else y
            _push(out, end, _combine(op, p, q))
            if end == hi:
                return
            if x == end:
                i += 1
            if y == end:
                j += 1


def _prefix(p, n):
    """Power sums at 0 through n-1, factored through the first three."""
    if n <= 1:
        return p[0] * n
    t = n * (n - 1) // 2
    u = t * (2 * n - 1) // 3
    total = n * p[0] + t * p[1] + u * p[2]
    if len(p) > 3:
        q = t * t
        total += p[3] * q
        if len(p) > 4:
            total += p[4] * (u * (6 * t - 1) // 5)
        if len(p) > 5:
            total += p[5] * (q * (4 * t - 1) // 3)
        if len(p) > 6:
            total += p[6] * (u * (12 * q - 6 * t + 1) // 7)
        if len(p) > 7:
            total += p[7] * (q * (6 * q - 4 * t + 1) // 3)
        if len(p) > 8:
            total += p[8] * (u * ((40 * t - 40) * q + 18 * t - 3) // 15)
    return total


def solve(n, expr):
    if n == 0:
        return 0
    pieces = []
    _pieces(expr, 0, n, pieces)
    total = lo = 0
    for hi, p in pieces:
        length = hi - lo
        if len(p) == 1:
            total += p[0] * length
        elif len(p) == 2:
            total += p[0] * length + p[1] * ((lo + hi - 1) * length // 2)
        elif length == 1:
            value = 0
            for coefficient in reversed(p):
                value = value * lo + coefficient
            total += value
        else:
            total += _prefix(p, hi) - _prefix(p, lo)
        lo = hi
    return total
