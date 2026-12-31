"""Exact sums of sparse polynomials over nested nonnegative affine ranges."""


def _at_origin(node):
    if type(node) is int:
        return node
    if node[0] == "var":
        return 0
    op, x, y = node
    a = _at_origin(x)
    if op == "*":
        return a * _at_origin(y) if a else 0
    return a + _at_origin(y) if op == "+" else a - _at_origin(y)


def _expand(node):
    # Each variable has a four-bit exponent. Total degree never exceeds ten,
    # so multiplying monomials by adding their codes cannot carry.
    if type(node) is int:
        return {0: node} if node else {}
    if node[0] == "var":
        return {1 << (4 * node[1]): 1}
    op, x, y = node
    if op == "-" and x == y:
        return {}
    left = _expand(x)
    if op == "*":
        if not left:
            return {}
        right = _expand(y)
        if len(right) < len(left):
            left, right = right, left
        if len(left) == 1:
            (i, a), = left.items()
            return {i + j: a * b for j, b in right.items()}
        terms = {}
        for i, a in left.items():
            for j, b in right.items():
                k = i + j
                terms[k] = terms.get(k, 0) + a * b
        return {k: v for k, v in terms.items() if v}
    sign = 1 if op == "+" else -1
    for k, v in _expand(y).items():
        value = left.get(k, 0) + sign * v
        if value:
            left[k] = value
        else:
            del left[k]
    return left


def _powers():
    # Row p gives 2520 * sum(x**p for x in range(n)), low power first.
    # The common denominator lcm(1,...,10) suffices because summing
    # falling powers of degree j divides the next falling power by j+1.
    return (
        (0, 2520),
        (0, -1260, 1260),
        (0, 420, -1260, 840),
        (0, 0, 630, -1260, 630),
        (0, -84, 0, 840, -1260, 504),
        (0, 0, -210, 0, 1050, -1260, 420),
        (0, 60, 0, -420, 0, 1260, -1260, 360),
        (0, 0, 210, 0, -735, 0, 1470, -1260, 315),
        (0, -84, 0, 560, 0, -1176, 0, 1680, -1260, 280),
        (0, 0, -378, 0, 1260, 0, -1764, 0, 1890, -1260, 252),
    )


def _moment(stop, power):
    if not power:
        return stop
    if power == 1:
        return stop * (stop - 1) // 2
    if power == 2:
        return stop * (stop - 1) * (2 * stop - 1) // 6
    if power == 3:
        return (stop * (stop - 1) // 2) ** 2
    value = 0
    for factor in reversed(_powers()[power]):
        value = value * stop + factor
    return value // 2520


def _constant(poly, shift, stop):
    mask = (1 << shift) - 1
    if stop == 1:
        return {k: v for k, v in poly.items() if k <= mask and v}
    seen = {0: stop}
    out = {}
    for key, coefficient in poly.items():
        p = key >> shift
        if p not in seen:
            seen[p] = _moment(stop, p)
        rest = key & mask
        out[rest] = out.get(rest, 0) + coefficient * seen[p]
    return out


def _one_axis(poly, shift, offset, step, slope):
    # Substitute offset + slope*x once for each distinct inner power.
    mask = (1 << shift) - 1
    forms = _powers()
    out = {}
    if slope == 1 and offset <= 1:
        # Stops x and x+1 need no Taylor shift. The extra endpoint
        # contributes exactly x**p, including 1 when p is zero.
        for key, coefficient in poly.items():
            p = key >> shift
            base = key & mask
            for j, value in enumerate(forms[p]):
                if offset and j == p:
                    value += 2520
                if value:
                    k = base + j * step
                    out[k] = out.get(k, 0) + coefficient * value
        return out

    cache = {}
    for key, coefficient in poly.items():
        if not coefficient:
            continue
        p = key >> shift
        if p not in cache:
            row = forms[p]
            if offset:
                row = list(row)
                if offset == 1:
                    # S_p(x+1) = S_p(x) + x**p, including p=0.
                    row[p] += 2520
                else:
                    # In-place Horner composition with x + offset.
                    for first in range(p, -1, -1):
                        for j in range(first, p + 1):
                            row[j] += offset * row[j + 1]
            if slope == 1:
                cache[p] = [(step * j, v) for j, v in enumerate(row) if v]
            else:
                cache[p] = [(step * j, v * slope**j) for j, v in enumerate(row) if v]
        base = key & mask
        for delta, value in cache[p]:
            k = base + delta
            out[k] = out.get(k, 0) + coefficient * value
    return out


def _add_product(out, poly, offset, slopes):
    # Add poly times a linear form without a general polynomial product.
    for k, v in poly.items():
        if v:
            if offset:
                out[k] = out.get(k, 0) + v * offset
            for step, slope in slopes:
                j = k + step
                out[j] = out.get(j, 0) + v * slope
    return out


def _many_axes(poly, shift, offset, slopes):
    # Combine all the power sums by degree in the stop. Their constant
    # terms vanish. One Horner pass evaluates the whole polynomial.
    mask = (1 << shift) - 1
    forms = _powers()
    levels = [{} for _ in range((max(poly) >> shift) + 2)]
    for key, coefficient in poly.items():
        if coefficient:
            k = key & mask
            for j, v in enumerate(forms[key >> shift]):
                if v:
                    level = levels[j]
                    level[k] = level.get(k, 0) + coefficient * v
    for j in range(len(levels) - 1, 0, -1):
        _add_product(levels[j - 1], levels[j], offset, slopes)
    return levels[0]


def solve(bounds, expr):
    n = bounds[0][0]
    if not n or expr == 0:
        return 0
    if n == 1:
        # Every prefix is the all-zero prefix until the first nonunit stop.
        for row in bounds[1:]:
            if not row[0]:
                return 0
            if row[0] != 1:
                break
        else:
            return _at_origin(expr)
    if len(bounds) == 1:
        if type(expr) is int:
            return n * expr
        if expr[0] == "var":
            return n * (n - 1) // 2
    poly = _expand(expr)
    denominator = 1
    for i in range(len(bounds) - 1, 0, -1):
        if not poly:
            return 0
        shift = 4 * i
        row = bounds[i]
        offset = row[0]
        slopes = [(1 << (4 * j), v) for j, v in enumerate(row[1:]) if v]
        if not slopes:
            if not offset:
                return 0
            poly = _constant(poly, shift, offset)
        elif max(poly) < (1 << shift):
            # Unused loop indices still contribute the number of visits.
            poly = _add_product({}, poly, offset, slopes)
        elif len(slopes) == 1:
            step, slope = slopes[0]
            poly = _one_axis(poly, shift, offset, step, slope)
            denominator *= 2520
        else:
            poly = _many_axes(poly, shift, offset, slopes)
            denominator *= 2520

    total = 0
    for p, coefficient in poly.items():
        if coefficient:
            total += coefficient * _moment(n, p)
    return total // denominator
