"""Sum integer costs by updating the affected paths at guard transitions."""


def _test(op, value):
    if value < 0:
        return op in ("<", "<=", "!=")
    if value > 0:
        return op in (">", ">=", "!=")
    return op in ("==", "<=", ">=")


def _branches(e, n):
    """Initial child, other child and the points where they switch."""
    _, op, a, b, c, yes, no = e
    active = _test(op, c)
    if not active:
        yes, no = no, yes
    if not a:
        if not b:
            return yes, no, ()
        k = -c // b
        candidates = (k, k + 1)
    else:
        disc = b*b - 4*a*c
        if disc < 0:
            return yes, no, ()
        if not disc:
            s = 0
        elif not c:
            s = abs(b)
        else:
            from math import isqrt
            s = isqrt(disc)
        # Integer points on or between the roots have |2ax + b| <= s.
        numerator = -b if a > 0 else b
        denominator = 2 * abs(a)
        first = -((s - numerator) // denominator)
        last = (numerator + s) // denominator
        if first > last:
            return yes, no, ()
        if first == last:
            candidates = (first, first + 1)
        else:
            candidates = (first, first + 1, last, last + 1)
    changes = []
    for x in candidates:
        if 0 < x < n:
            take = _test(op, (a*x + b)*x + c)
            if take != active:
                changes.append(x)
                active = take
    return yes, no, changes


def _point(e, x):
    if type(e) is int:
        return e
    if e == "x":
        return x
    op = e[0]
    if op == "if":
        take = _test(e[1], (e[2]*x + e[3])*x + e[4])
        return _point(e[5] if take else e[6], x)
    left, right = _point(e[1], x), _point(e[2], x)
    if op == "*":
        return left * right
    return left + right if op == "+" else left - right


def _plan(e, n, parent, nodes, events, variable):
    """Build parent-first records and bound the sum of absolute coefficients."""
    if type(e) is int:
        return (e,), abs(e)
    if e == "x":
        return variable, 1
    op = e[0]
    bit = 1 << len(nodes)
    if op == "if":
        left, right, changes = _branches(e, n)
        if not changes:
            return _plan(left, n, parent, nodes, events, variable)
        for x in changes:
            events[x] = events.get(x, 0) | bit
    else:
        left, right = e[1], e[2]
    # The first child of a conditional is always the one currently selected.
    record = [0, op, None, None, parent]
    nodes.append(record)
    record[2], a = _plan(left, n, bit, nodes, events, variable)
    record[3], b = _plan(right, n, bit, nodes, events, variable)
    if op == "if":
        return record, max(a, b)
    return record, a*b if op == "*" else a+b


def _value(record):
    _, op, left, right, _ = record
    if op == "if":
        return left[0]
    if op == "*":
        return left[0] * right[0]
    if op == "+":
        return left[0] + right[0]
    return left[0] - right[0]


def _prefix(code, n, bits, half, mask):
    """Sum the packed polynomial on [0,n) using integer power sums."""
    if -half < code < half:
        return code * n
    code += half
    total = ((code & mask) - half) * n
    code >>= bits
    if n == 1:
        return total
    t = n*(n-1)//2
    if -half < code < half:
        return total + code*t
    code += half
    total += ((code & mask) - half) * t
    code >>= bits
    s = t*(2*n-1)//3
    if -half < code < half:
        return total + code*s

    power = 2
    u = t*t
    while code:
        code += half
        coefficient = (code & mask) - half
        code >>= bits
        if power == 2:
            weight = s
        elif power == 3:
            weight = u
        elif power == 4:
            weight = s*(6*t-1)//5
        elif power == 5:
            weight = u*(4*t-1)//3
        elif power == 6:
            weight = s*(12*u-6*t+1)//7
        elif power == 7:
            weight = u*(6*u-4*t+1)//3
        else:
            weight = s*(40*u*(t-1)+18*t-3)//15
        total += coefficient * weight
        power += 1
    return total


def solve(n, expr):
    """Return the exact integer cost over all n indices."""
    if not n:
        return 0
    if type(expr) is int:
        return n * expr
    if expr == "x":
        return n*(n-1)//2
    if n <= 2:
        return _point(expr, 0) + (_point(expr, 1) if n == 2 else 0)

    nodes, events, variable = [], {}, [0]
    root, bound = _plan(expr, n, 0, nodes, events, variable)
    if not bound:
        return 0
    # Evaluate at a power of two. Even the difference between two possible
    # root polynomials has every coefficient strictly inside half a digit.
    bits = bound.bit_length() + 2
    variable[0] = 1 << bits
    half, mask = variable[0] >> 1, variable[0] - 1
    for record in reversed(nodes):
        record[0] = _value(record)

    total = 0
    current = root[0]
    for x in sorted(events):
        flips = pending = events[x]
        while pending:
            # Descendants have larger bit indices. All changed inputs
            # arrive before their parent, even at a shared transition.
            i = pending.bit_length() - 1
            bit = 1 << i
            pending ^= bit
            record = nodes[i]
            if flips & bit:
                record[2], record[3] = record[3], record[2]
            updated = _value(record)
            if updated != record[0]:
                record[0] = updated
                pending |= record[4]
        if root[0] != current:
            # Replace the old polynomial by the new one from x onward.
            total += _prefix(current - root[0], x, bits, half, mask)
            current = root[0]
    return total + _prefix(current, n, bits, half, mask)
