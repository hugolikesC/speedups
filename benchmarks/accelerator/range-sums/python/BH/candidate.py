"""Exact scalar sums over nonnegative affine loop bounds."""


def _powers(r):
    """Nonzero (power, coefficient) pairs for 2520 times sum(i**r, i < n)."""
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
    )[r]


def _moment(n, r):
    if r == 0:
        return n
    if r == 1:
        return n * (n - 1) // 2
    if r == 2:
        return n * (n - 1) * (2 * n - 1) // 6
    if r == 3:
        return (n * (n - 1) // 2) ** 2
    value = 0
    for power, coefficient in _powers(r):
        value += coefficient * n**power
    return value // 2520


def _polynomial(expr, depth):
    # The lowest nibble tracks the current innermost index. Adding keys
    # multiplies monomials since no exponent can carry into the next nibble.
    if type(expr) is int:
        return {0: expr} if expr else {}
    if expr[0] == "var":
        return {1 << (4 * (depth - expr[1] - 1)): 1}
    op, a, b = expr
    if op == "-" and a == b:
        return {}
    left = _polynomial(a, depth)
    if op == "*" and not left:
        return {}
    right = _polynomial(b, depth)
    if op != "*":
        for key, value in right.items():
            old = left.get(key, 0)
            new = old + value if op == "+" else old - value
            if new:
                left[key] = new
            else:
                del left[key]
        return left
    if not right:
        return {}
    if len(left) > len(right):
        left, right = right, left
    if len(left) == 1:
        (shift, scale), = left.items()
        return {key + shift: scale * v for key, v in right.items()}
    out = {}
    for i, x in left.items():
        for j, y in right.items():
            key = i + j
            out[key] = out.get(key, 0) + x * y
    return {key: v for key, v in out.items() if v}


def _fixed(poly, stop):
    """A rectangular inner loop needs numeric moments only."""
    if stop == 0:
        return {}
    if stop == 1:
        return {key >> 4: v for key, v in poly.items() if key & 15 == 0}
    moments = {0: stop}
    out = {}
    for key, v in poly.items():
        r = key & 15
        if r not in moments:
            moments[r] = _moment(stop, r)
        k = key >> 4
        out[k] = out.get(k, 0) + v * moments[r]
    return {key: v for key, v in out.items() if v}


def _unit(poly, axis, extra):
    """Stop is exactly one outer index, possibly plus one."""
    out = {}
    for key, value in poly.items():
        base = key >> 4
        r = key & 15
        for power, coefficient in _powers(r):
            k = base + power * axis
            out[k] = out.get(k, 0) + coefficient * value
        if extra:
            # Extending range(x) to range(x + 1) contributes x**r once.
            k = base + r * axis
            out[k] = out.get(k, 0) + 2520 * value
    return {key: v for key, v in out.items() if v}


def _affine(poly, bound, highest):
    """Combine terms by power of the stop and perform Horner substitution."""
    buckets = [{} for _ in range(highest + 2)]
    for key, value in poly.items():
        base = key >> 4
        for power, coefficient in _powers(key & 15):
            bucket = buckets[power]
            bucket[base] = bucket.get(base, 0) + coefficient * value
    previous = buckets.pop()
    for result in reversed(buckets):
        for key, v in previous.items():
            if v:
                for shift, factor in bound:
                    k = key + shift
                    result[k] = result.get(k, 0) + v * factor
        previous = result
    return {key: v for key, v in previous.items() if v}


def _quadratic(n, c, a, poly):
    """Contract a quadratic directly over i < n and j < c + a*i."""
    # Keys 0, 1, 2, 16, 17, 32 denote 1, j, j*j, i, i*j, i*i.
    first = n * (n - 1) // 2
    second = first * (2 * n - 1) // 3
    third = first * first
    total = 0
    for key, coefficient in poly.items():
        if key == 0:
            weight = c * n + a * first
        elif key == 16:
            weight = c * first + a * second
        elif key == 32:
            weight = c * second + a * third
        elif key == 1:
            weight = (c * (c - 1) * n + a * (2 * c - 1) * first + a * a * second) // 2
        elif key == 17:
            weight = (c * (c - 1) * first + a * (2 * c - 1) * second + a * a * third) // 2
        else:
            weight = (c * (c - 1) * (2 * c - 1) * n
                      + a * (6 * c * (c - 1) + 1) * first
                      + 3 * a * a * (2 * c - 1) * second + 2 * a**3 * third) // 6
        total += coefficient * weight
    return total


def solve(bounds, expr):
    n = bounds[0][0]
    if not n or expr == 0:
        return 0
    depth = len(bounds)
    literal = type(expr) is int
    if literal or expr[0] == "var":
        if depth == 1:
            return expr * n if literal else n * (n - 1) // 2
        if depth == 2:
            c, a = bounds[1]
            s = n * (n - 1) // 2
            if literal:
                return expr * (c * n + a * s)
            squares = s * (2 * n - 1) // 3
            if expr[1] == 0:
                return c * s + a * squares
            return (c * (c - 1) * n + (2 * c - 1) * a * s + a * a * squares) // 2

    if depth == 1:
        op, left, right = expr
        if ((type(left) is int or left[0] == "var")
                and (type(right) is int or right[0] == "var")):
            first = n * (n - 1) // 2
            x = left * n if type(left) is int else first
            y = right * n if type(right) is int else first
            if op == "+":
                return x + y
            if op == "-":
                return x - y
            if type(left) is int:
                return left * y
            if type(right) is int:
                return right * x
            return first * (2 * n - 1) // 3
    if depth > 1 and not any(bounds[-1]):
        return 0
    poly = _polynomial(expr, depth)
    divisor = 1
    for i in range(depth - 1, 0, -1):
        if not poly:
            return 0
        row = bounds[i]
        if i == 1 and len(poly) <= 6 and all(k in (0, 1, 2, 16, 17, 32) for k in poly):
            return _quadratic(n, row[0], row[1], poly) // divisor
        terms = [(1 << (4 * j), a) for j, a in enumerate(reversed(row[1:])) if a]
        if not terms:
            poly = _fixed(poly, row[0])
            continue
        highest = max(key & 15 for key in poly)
        if highest == 0:
            # With no inner variable, the sum is simply the stop times the body.
            if row[0]:
                terms.append((0, row[0]))
            result = {}
            for key, v in poly.items():
                base = key >> 4
                for shift, a in terms:
                    k = base + shift
                    result[k] = result.get(k, 0) + v * a
            poly = {k: v for k, v in result.items() if v}
            continue
        if len(terms) == 1 and terms[0][1] == 1 and row[0] <= 1:
            poly = _unit(poly, terms[0][0], row[0])
        else:
            if row[0]:
                terms.append((0, row[0]))
            poly = _affine(poly, terms, highest)
        divisor *= 2520

    total = 0
    for power, value in poly.items():
        total += value * _moment(n, power)
    return total // divisor
