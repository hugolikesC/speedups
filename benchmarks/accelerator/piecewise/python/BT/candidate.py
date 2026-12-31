"""Sum polynomial runs by propagating simultaneous changes up the tree."""


def _switches(op, a, b, c, n):
    # Convert ordered comparisons to an integer polynomial <= 0.
    # Equality and its complement share their switch positions.
    equal = op == "==" or op == "!="
    if op == ">" or op == ">=":
        a, b, c = -a, -b, -c
    if op == "<" or op == ">":
        c += 1
    initial = ((c == 0) != (op == "!=")) if equal else c <= 0
    if n == 1 or (not a and not b):
        return initial, ()

    # Complementing a predicate preserves its switch positions. For a
    # downward parabola, the complement of P <= 0 is 1-P <= 0.
    if a < 0 or (not a and b < 0):
        a, b, c = -a, -b, -c if equal else 1 - c
    if not a:
        if not equal:
            cut = (-c) // b + 1
            return initial, (cut,) if 0 < cut < n else ()
        root, rem = divmod(-c, b)
        if rem:
            return initial, ()
        lo, hi = root, root + 1
    else:
        disc = b * b - 4 * a * c
        if disc < 0:
            return initial, ()
        if disc:
            from math import isqrt
            radius = isqrt(disc)
        else:
            radius = 0
        width = 2 * a
        if equal:
            if radius * radius != disc:
                return initial, ()
            # Distinct adjacent roots contribute two toggles at the same
            # position. The event mask below removes that pair.
            numerators = (-b - radius, -b + radius) if radius else (-b,)
            events = []
            for value in numerators:
                root, rem = divmod(value, width)
                if not rem and 0 <= root < n:
                    if root:
                        events.append(root)
                    if root + 1 < n:
                        events.append(root + 1)
            return initial, events
        # (2*a*x+b)^2 <= disc is an integer interval, possibly empty.
        lo = -((b + radius) // width)
        hi = (radius - b) // width + 1
    if hi <= lo:
        return initial, ()
    return initial, tuple(x for x in (lo, hi) if 0 < x < n)


def _plan(node, n, nodes, events):
    # Entries contain an operation, its children and a single parent bit.
    # Children are numbered first so simultaneous changes propagate in order.
    if type(node) is not tuple:
        nodes.append([node, -1, -1, 0])
        return len(nodes) - 1, int(node == "x")
    tag = node[0]
    if tag == "if":
        _, test, a, b, c, yes, no = node
        if yes == no:
            return _plan(yes, n, nodes, events)
        initial, changes = _switches(test, a, b, c, n)
        if not initial:
            yes, no = no, yes
        if not changes:
            return _plan(yes, n, nodes, events)
        lhs, rhs = yes, no
        tag = None
    else:
        lhs, rhs = node[1], node[2]
    left, dl = _plan(lhs, n, nodes, events)
    right, dr = _plan(rhs, n, nodes, events)
    index = len(nodes)
    bit = 1 << index
    nodes[left][3] = nodes[right][3] = bit
    if tag is None:
        for pos in changes:
            events[pos] = events.get(pos, 0) ^ bit
    nodes.append([tag, left, right, 0])
    return index, dl + dr if tag == "*" else max(dl, dr)


def _combine(tag, u, v):
    if tag == "+":
        return tuple(map(int.__add__, u, v))
    if tag == "-":
        return tuple(map(int.__sub__, u, v))
    return tuple(map(int.__mul__, u, v))


def _total(samples, start, stop):
    # Values at 0..degree identify the active polynomial, including when
    # those sample indices are outside the interval where it is selected.
    if stop <= len(samples):
        return sum(samples[start:stop])
    total = samples[0] * (stop - start)
    if len(samples) == 1:
        return total
    if len(samples) <= 3:
        first = samples[1] - samples[0]
        total += first * (stop - start) * (start + stop - 1) // 2
        if len(samples) == 3:
            second = samples[2] - samples[1] - first
            total += second * (stop * (stop - 1) * (stop - 2)
                               - start * (start - 1) * (start - 2)) // 6
        return total
    upper, lower = stop, start
    for j in range(1, len(samples)):
        samples = tuple(map(int.__sub__, samples[1:], samples))
        upper = upper * (stop - j) // (j + 1)
        lower = lower * (start - j) // (j + 1)
        total += samples[0] * (upper - lower)
    return total


def solve(n, expr):
    if n == 0:
        return 0
    if type(expr) is int:
        return expr * n
    if type(expr) is str:
        return n * (n - 1) // 2

    nodes = []
    events = {}
    root, degree = _plan(expr, n, nodes, events)
    size = min(n, degree + 1)
    indices = tuple(range(size))
    values = []
    for tag, left, right, _ in nodes:
        if left < 0:
            value = indices if tag == "x" else (tag,) * size
        elif tag is None:
            value = values[left]
        else:
            value = _combine(tag, values[left], values[right])
        values.append(value)

    active = values[root]
    start = answer = 0
    for pos in sorted(events):
        pending = switches = events[pos]
        while pending:
            bit = pending & -pending
            pending ^= bit
            i = bit.bit_length() - 1
            tag, left, right, parent = nodes[i]
            if tag is None:
                if switches & bit:
                    nodes[i][1], nodes[i][2] = right, left
                    left = right
                value = values[left]
            else:
                value = _combine(tag, values[left], values[right])
            if value != values[i]:
                values[i] = value
                pending |= parent
        if values[root] != active:
            answer += _total(active, start, pos)
            active, start = values[root], pos
    return answer + _total(active, start, n)
