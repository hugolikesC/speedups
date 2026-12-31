"""Follow the active expression until its next possible change."""


def _choose(node, x, stop):
    _, op, a, b, c, yes, no = node
    # Reduce to == 0 or > 0. An integer at least zero becomes positive
    # after adding one. Complementing a test just swaps its two arms.
    if op in ("<", "<=", "!="):
        yes, no = no, yes
    if op in ("<", ">="):
        c += 1

    v = (a * x + b) * x + c
    if op in ("==", "!="):
        if v == 0:
            return (x + 1 if a or b else stop), yes
        branch = no
        if v < 0:
            a, b, v = -a, -b, -v
    elif v > 0:
        branch = yes
    else:
        # 1-P is positive for exactly the integer values where P <= 0.
        branch = no
        a, b, v = -a, -b, 1 - v

    # At displacement j the selected arm remains valid while
    # Q(j) = a*j*j + slope*j + v is positive. Here Q(0) = v > 0.
    if not a:
        if b < 0:
            stop = min(stop, x + 1 + (v - 1) // (-b))
        return stop, branch

    slope = 2 * a * x + b
    last = stop - 1 - x
    if a > 0:
        # The first nonnegative forward difference marks a discrete minimum.
        if a + slope >= 0:
            return stop, branch
        last = min(last, -((slope + a) // (2 * a)))
    if (a * last + slope) * last + v > 0:
        return stop, branch

    # On the decreasing convex prefix, or to the right of a positive
    # point on a concave parabola, nonpositive values form a suffix.
    first = 0
    while last - first > 1:
        mid = (first + last) // 2
        if (a * mid + slope) * mid + v > 0:
            first = mid
        else:
            last = mid
    return x + last, branch


def _active(node, x, stop, decisions):
    # Every stored decision covers x until its exclusive end. The cursor
    # moves forward only. Unselected children have no setup cost.
    while type(node) is tuple and node[0] == "if":
        key = id(node)
        choice = decisions.get(key)
        if choice is None or choice[0] <= x:
            choice = decisions[key] = _choose(node, x, stop)
        if choice[0] < stop:
            stop = choice[0]
        node = choice[1]

    if type(node) is int:
        return stop, 0, node
    if node == "x":
        return stop, 1, (0, 1)

    op, left, right = node
    stop, dl, p = _active(left, x, stop, decisions)
    if op == "*" and dl == 0 and p == 0:
        return stop, 0, 0
    stop, dr, q = _active(right, x, stop, decisions)
    if not (dl or dr):
        if op == "+":
            return stop, 0, p + q
        if op == "-":
            return stop, 0, p - q
        return stop, 0, p * q

    if op == "*":
        if not dr and q == 0:
            return stop, 0, 0
        degree = dl + dr
    else:
        degree = max(dl, dr)
    if degree > 1:
        return stop, degree, (op, p, q)

    # Affine values are pairs (constant, slope). Collapse cancellation too.
    u, v = p if dl else (p, 0)
    s, t = q if dr else (q, 0)
    if op == "+":
        bias, slope = u + s, v + t
    elif op == "-":
        bias, slope = u - s, v - t
    else:
        bias, slope = u * s, u * t + s * v
    if not slope:
        return stop, 0, bias
    return stop, 1, (bias, slope)


def _sample(p, x):
    if type(p) is int:
        return p
    if len(p) == 2:
        return p[0] + p[1] * x
    op, left, right = p
    a = _sample(left, x)
    b = _sample(right, x)
    if op == "*":
        return a * b
    if op == "+":
        return a + b
    return a - b


def _higher(p, degree, start, count):
    width = min(degree + 1, count)
    row = [_sample(p, start + i) for i in range(width)]
    if width == count:
        return sum(row)
    # With j starting at zero, the weight of difference j is C(count,j+1).
    weight = count
    result = weight * row[0]
    for j in range(1, width):
        for i in range(width - j):
            row[i] = row[i + 1] - row[i]
        weight = weight * (count - j) // (j + 1)
        result += weight * row[0]
    return result


def solve(n, expr):
    decisions = {}
    start = total = 0
    while start < n:
        end, degree, p = _active(expr, start, n, decisions)
        count = end - start
        if degree == 0:
            total += p * count
        elif degree == 1:
            total += count * (2 * p[0] + (start + end - 1) * p[1]) // 2
        else:
            total += _higher(p, degree, start, count)
        start = end
    return total
