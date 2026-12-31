"""Sum guarded integer polynomials over a half-open index range."""


def _isqrt(n):
    # Start above the root. Each decreasing Newton step stays at or above
    # the floor, and can stop decreasing only when the floor is reached.
    if n < 2:
        return n
    r = 1 << ((n.bit_length() + 1) // 2)
    while True:
        next_r = (r + n // r) // 2
        if next_r >= r:
            return r
        r = next_r


def _inside(a, b, c, equal, start):
    # Positive leading coefficient. Return the integer runs for == 0 or <= 0.
    if not a:
        end, rem = divmod(-c, b)
        if equal:
            return () if rem else ((end, end + 1),)
        return ((start, end + 1),)

    discriminant = b * b - 4 * a * c
    if discriminant < 0:
        return ()
    radius = abs(b) if not c else _isqrt(discriminant)
    scale = 2 * a
    if not equal:
        # -radius <= scale*x + b <= radius, with inclusive endpoints.
        return ((-((b + radius) // scale), (radius - b) // scale + 1),)
    if radius * radius != discriminant:
        return ()
    roots = []
    x, rem = divmod(-b - radius, scale)
    if not rem:
        roots.append((x, x + 1))
    if radius:
        x, rem = divmod(radius - b, scale)
        if not rem:
            roots.append((x, x + 1))
    return roots


def _combine(op, p, q):
    # Coefficients are in order of increasing powers.
    if len(p) == len(q) == 1:
        if op == "+":
            return (p[0] + q[0],)
        if op == "-":
            return (p[0] - q[0],)
        return (p[0] * q[0],)
    if op == "*":
        if len(p) > len(q):
            p, q = q, p
        if len(p) == 1:
            if p[0] == 0:
                return (0,)
            if p[0] == 1:
                return q
            return tuple(p[0] * v for v in q)
        if p == (0, 1):
            return (0,) + q
        if q == (0, 1):
            return (0,) + p
        out = [0] * (len(p) + len(q) - 1)
        for i, u in enumerate(p):
            if u:
                for j, v in enumerate(q):
                    out[i + j] += u * v
        return tuple(out)

    out = list(p) + [0] * (len(q) - len(p))
    if op == "+":
        for i, v in enumerate(q):
            out[i] += v
    else:
        for i, v in enumerate(q):
            out[i] -= v
    while len(out) > 1 and not out[-1]:
        out.pop()
    return tuple(out)


def _pieces(tree, lo, hi):
    # Each pair is an exclusive end and the polynomial since the previous end.
    if type(tree) is int:
        return [(hi, (tree,))]
    if tree == "x":
        return [(hi, (0, 1))]
    op = tree[0]
    if op != "if":
        left = _pieces(tree[1], lo, hi)
        right = _pieces(tree[2], lo, hi)
        if len(left) == len(right) == 1:
            return [(hi, _combine(op, left[0][1], right[0][1]))]
        i = j = 0
        runs = []
        while True:
            u, p = left[i]
            v, q = right[j]
            end = u if u < v else v
            runs.append((end, _combine(op, p, q)))
            if end == hi:
                return runs
            if u == end:
                i += 1
            if v == end:
                j += 1

    _, relation, a, b, c, yes, no = tree
    equal = relation in ("==", "!=")
    if relation in (">", ">=", "!="):
        yes, no = no, yes
    if relation in ("<", ">="):
        c += 1
    # The only remaining tests are P == 0 and P <= 0.
    if hi == lo + 1 or not (a or b):
        value = (a * lo + b) * lo + c
        take = value == 0 if equal else value <= 0
        return _pieces(yes if take else no, lo, hi)
    if (a or b) < 0:
        a, b, c = -a, -b, -c
        if not equal:
            # P <= 0 is the complement of 1 - P <= 0 on integers.
            c += 1
            yes, no = no, yes

    runs = []
    cursor = lo
    for first, end in _inside(a, b, c, equal, lo):
        first = max(first, cursor)
        end = min(end, hi)
        if first >= end:
            continue
        if first == lo and end == hi:
            return _pieces(yes, lo, hi)
        if cursor < first:
            runs.extend(_pieces(no, cursor, first))
        runs.extend(_pieces(yes, first, end))
        cursor = end
    if not runs:
        return _pieces(no, lo, hi)
    if cursor < hi:
        runs.extend(_pieces(no, cursor, hi))
    return runs


def _prefix(p, t):
    # Power sums for 0 <= x < t, factored using u = (t-1)*t. Degree 2..8.
    u = t * (t - 1)
    v = u * (2 * t - 1)
    total = p[0] * t + p[1] * (u // 2) + p[2] * (v // 6)
    size = len(p)
    if size > 3:
        w = u * u
        total += p[3] * (w // 4)
    if size > 4:
        total += p[4] * (v * (3 * u - 1) // 30)
    if size > 5:
        total += p[5] * (w * (2 * u - 1) // 12)
    if size > 6:
        total += p[6] * (v * (3 * w - 3 * u + 1) // 42)
    if size > 7:
        total += p[7] * (w * (3 * w - 4 * u + 2) // 24)
    if size > 8:
        total += p[8] * (v * ((5 * u - 10) * w + 9 * u - 3) // 90)
    return total


def solve(n, expr):
    if not n:
        return 0
    total = lo = 0
    for hi, p in _pieces(expr, 0, n):
        if len(p) == 1:
            total += p[0] * (hi - lo)
        elif len(p) == 2:
            total += (hi - lo) * (2 * p[0] + (hi + lo - 1) * p[1]) // 2
        elif hi == lo + 1:
            value = 0
            for coeff in reversed(p):
                value = value * lo + coeff
            total += value
        else:
            total += _prefix(p, hi)
            if lo:
                total -= _prefix(p, lo)
        lo = hi
    return total
