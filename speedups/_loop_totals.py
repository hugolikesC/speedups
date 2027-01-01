"""Exact totals for two regular schedules and positional digit charges."""


def meetings(left, right, check):
    if not left or not right:
        return 0
    a, p = min(left[0], left[-1]), abs(left.step)
    b, q = min(right[0], right[-1]), abs(right.step)
    start = max(a, b)
    stop = min(max(left[0], left[-1]), max(right[0], right[-1]))
    if start > stop:
        return 0
    if check:
        # At each left departure in the common time span, the right
        # timetable's cumulative count jumps by one exactly on a match.
        from .rounded import _linear
        index = (start - a + p - 1) // p
        size = (stop - a) // p + 1 - index
        phase = a + index * p - b
        return _linear(size, p, phase, q) - _linear(size, p, phase - 1, q)

    from math import gcd
    g = gcd(p, q)
    shift, remainder = divmod(b - a, g)
    if remainder:
        return 0
    stride = q // g
    index = (shift * pow(p // g, -1, stride)) % stride if stride > 1 else 0
    gap = p * stride
    first = start + (a + index * p - start) % gap
    return 1 + (stop - first) // gap


def digits(n, weights, check):
    base = len(weights)
    if check:
        # Group the integers by their quotient, append one last digit
        # and omit the digit that would have represented the label zero.
        # Building the upper bound one digit at a time gives T(n) from
        # T(n // base), including the final partial group.
        stack = []
        while n:
            n, r = divmod(n, base)
            stack.append(r)
        q = prefix_charge = total = 0
        for r in reversed(stack):
            total = (base * total + r * prefix_charge + q * sum(weights)
                     + sum(weights[:r]) - weights[0])
            q = base * q + r
            prefix_charge += weights[r]
        return total

    prefix = [0]
    for weight in weights:
        prefix.append(prefix[-1] + weight)
    total, place = 0, 1
    while place < n:
        cycles, tail = divmod(n, place * base)
        last, width = divmod(tail, place)
        # The first 'place' labels have no digit in this position.
        total += place * (cycles * prefix[-1] + prefix[last] - weights[0])
        total += width * weights[last]
        place *= base
    return total


def evaluate(request, check):
    kind, args = request
    if kind == "meetings":
        return meetings(*args, check)
    if kind == "digits":
        return digits(*args, check)
    if kind == "walk":
        from .walk import _reference, _solve
        links, costs, queries, sign = args
        solve = _reference if check else _solve
        return sign * solve(links, costs, queries)[0][1]
    if kind == "price":
        if check:
            from ._piecewise_check import oracle
            return oracle(*args)
        from .piecewise import _solve
        return _solve(*args)
    raise ValueError("unknown loop calculation")
