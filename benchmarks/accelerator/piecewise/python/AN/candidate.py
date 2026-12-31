"""Sweep exact guard changes and integrate polynomial jumps at their positions."""

from math import isqrt


def _changes(op, a, b, c):
    """Integer positions where the comparison differs from its previous value."""
    lead = a or b
    if not lead:
        return ()
    equality = op == "==" or op == "!="
    # Complementary conditions have identical transition positions. A
    # negative leading term reverses which pair needs an open interior.
    strict = (op in ("<", ">=")) == (lead > 0)
    if lead < 0:
        a, b, c = -a, -b, -c
    if not a:
        if equality:
            root, rem = divmod(-c, b)
            return () if rem else (root, root + 1)
        return ((-c - strict) // b + 1,)

    discr = b * b - 4 * a * c
    if not equality and strict:
        discr -= 1
    if discr < 0:
        return ()
    radius = isqrt(discr)
    step = 2 * a
    first = -((b + radius) // step)
    last = (radius - b) // step
    if first > last:
        return ()
    if not equality:
        return first, last + 1

    if radius * radius != discr:
        return ()
    left = first * step == -b - radius
    right = last * step == -b + radius
    if left and right:
        if last <= first + 1:
            return first, last + 1
        return first, first + 1, last, last + 1
    if left:
        return first, first + 1
    if right:
        return last, last + 1
    return ()


def _arithmetic(op, p, q):
    # Constants stay as integers. A tuple is in ascending order of powers.
    if type(p) is int:
        if type(q) is int:
            if op == "*":
                return p * q
            return p + q if op == "+" else p - q
        if op == "-":
            return (p - q[0],) + tuple(-v for v in q[1:])
        p, q = q, p
    if type(q) is int:
        if op == "*":
            if q == 0:
                return 0
            return p if q == 1 else tuple(v * q for v in p)
        constant = p[0] + q if op == "+" else p[0] - q
        return (constant,) + p[1:]
    if op == "*":
        if p == (0, 1):
            return (0,) + q
        if q == (0, 1):
            return (0,) + p
        out = [0] * (len(p) + len(q) - 1)
        for i, u in enumerate(p):
            if u:
                for j, v in enumerate(q):
                    out[i + j] += u * v
    else:
        out = list(p)
        if len(p) < len(q):
            out.extend([0] * (len(q) - len(p)))
        if op == "+":
            for i, v in enumerate(q):
                out[i] += v
        else:
            for i, v in enumerate(q):
                out[i] -= v
    return tuple(out)


def _build(expr, n, events):
    if type(expr) is int:
        return expr, None
    if expr == "x":
        return (0 if n == 1 else (0, 1)), None
    op = expr[0]
    cuts = ()
    if op == "*" and (expr[1] == 0 or expr[2] == 0):
        return 0, None
    if op == "if":
        _, test, a, b, c, yes, no = expr
        if c < 0:
            take = test in ("<", "<=", "!=")
        elif c > 0:
            take = test in (">", ">=", "!=")
        else:
            take = test in ("==", "<=", ">=")
        if n != 1:
            cuts = [t for t in _changes(test, a, b, c) if 0 < t < n]
        if not cuts:
            return _build(yes if take else no, n, events)
        op = 1 if take else 2

    p, left = _build(expr[-2], n, events)
    q, right = _build(expr[-1], n, events)
    if cuts:
        if left is None and right is None and p == q:
            return p, None
        value = p if op == 1 else q
    else:
        value = _arithmetic(op, p, q)
        if left is None and right is None:
            return value, None

    # Each dynamic node stores an operator or active arm, its current
    # operand values, a parent link and its operand slot in that parent.
    # Links point upward only. No expression plan survives this call.
    link = [op, p, q, None, 0]
    if left is not None:
        left[3], left[4] = link, 1
    if right is not None:
        right[3], right[4] = link, 2
    for t in cuts:
        events.setdefault(t, []).append(link)
    return value, link


def _switch(link):
    link[0] = 3 - link[0]
    value = link[link[0]]
    while link[3] is not None:
        slot = link[4]
        link = link[3]
        if link[slot] == value:
            return None
        link[slot] = value
        op = link[0]
        if type(op) is int:
            # An inactive arm must still remember its updated value.
            if op != slot:
                return None
        else:
            value = _arithmetic(op, link[1], link[2])
    return value


def _numerator(n, p):
    """2520 times the polynomial sum over the half-open prefix [0, n)."""
    if type(p) is int:
        return 2520 * n * p
    u = n * (n - 1)
    result = 2520 * n * p[0] + 1260 * u * p[1]
    degree = len(p) - 1
    if degree == 1:
        return result
    even = 420 * p[2]
    odd = 630 * p[3] if degree >= 3 else 0
    if degree >= 4:
        even += 84 * (3 * u - 1) * p[4]
    if degree >= 5:
        odd += 210 * (2 * u - 1) * p[5]
    if degree >= 6:
        even += 60 * (3 * u * (u - 1) + 1) * p[6]
    if degree >= 7:
        odd += 105 * ((3 * u - 4) * u + 2) * p[7]
    if degree == 8:
        even += 28 * (((5 * u - 10) * u + 9) * u - 3) * p[8]
    return result + u * ((2 * n - 1) * even + u * odd)


def solve(n, expr):
    """Return the exact sum of the supplied integer costs."""
    if not n:
        return 0
    events = {}
    current, _ = _build(expr, n, events)
    if not events:
        if type(current) is int:
            return n * current
        return _numerator(n, current) // 2520
    total = 0
    for position in sorted(events):
        before = current
        for link in events[position]:
            changed = _switch(link)
            if changed is not None:
                current = changed
        if before != current:
            jump = _arithmetic("-", before, current)
            total += _numerator(position, jump)
    return (total + _numerator(n, current)) // 2520
