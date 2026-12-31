"""Advance a repeating affine schedule using exact integer arithmetic."""

from operator import mul, sub


def _step(state, rows):
    # Read all fields from the previous state. The short dense loops keep
    # the input vector in locals and avoid a separate iterator per row.
    d = len(state)
    if d == 2:
        x, y = state
        return [a*x + b*y + c for a, b, c in rows]
    if d == 3:
        x, y, z = state
        return [a*x + b*y + c*z + k for a, b, c, k in rows]
    if d == 4:
        x, y, z, w = state
        return [a*x + b*y + c*z + e*w + k for a, b, c, e, k in rows]
    if d == 5:
        x, y, z, w, u = state
        return [a*x + b*y + c*z + e*w + f*u + k for a, b, c, e, f, k in rows]
    if d == 6:
        x, y, z, w, u, v = state
        return [a*x + b*y + c*z + e*w + f*u + g*v + k
                for a, b, c, e, f, g, k in rows]
    # map stops at the shorter input, leaving the offset for sum's start.
    return [sum(map(mul, row, state), row[-1]) for row in rows]


def _compose(outer, inner):
    """Return outer after inner, omitting the constant homogeneous row."""
    d = len(inner)
    columns = None
    product = []
    for row in outer:
        bias = row[-1]
        nonzero = d + (bias == 0) - row.count(0)
        if nonzero == 0:
            product.append(row)
            continue
        if nonzero == 1:
            for index, weight in enumerate(row):
                if weight:
                    break
            source = inner[index]
            if weight == 1 and not bias:
                product.append(source)
                continue
            result = list(source) if weight == 1 else [weight*x for x in source]
        else:
            if nonzero * 2 <= d:
                weights, selected = zip(*((w, r) for w, r in zip(row, inner) if w))
                cols = zip(*selected)
            else:
                if columns is None:
                    columns = tuple(zip(*inner))
                weights = row[:-1]
                cols = columns
            width = len(weights)
            if width == 2:
                a, b = weights
                result = [a*x + b*y for x, y in cols]
            elif width == 3:
                a, b, c = weights
                result = [a*x + b*y + c*z for x, y, z in cols]
            elif width == 4:
                a, b, c, e = weights
                result = [a*x + b*y + c*z + e*w for x, y, z, w in cols]
            else:
                result = [sum(map(mul, weights, col)) for col in cols]
        result[-1] += bias
        product.append(tuple(result))
    return tuple(product)


def _extrapolate(levels, remaining):
    # These are the latest backward differences, including the state.
    result = list(levels[0])
    coefficient = 1
    for order, vector in enumerate(levels[1:], 1):
        coefficient = coefficient * (remaining + order - 1) // order
        for i, value in enumerate(vector):
            result[i] += coefficient * value
    return tuple(result)


def _periods(state, schedule, count):
    # At a fixed phase, changes evolve under the same linear operator.
    # Probe at most d+1 periods. Only exact vector identities permit a jump.
    d = len(state)
    history = [state]
    changes = {}
    levels = [state]
    for t in range(1, d + 2):
        for step in schedule:
            state = _step(state, step)
        state = tuple(state)
        if t == count or state == history[-1]:
            return state
        delta = tuple(map(sub, state, history[-1]))
        start = changes.get(delta)
        if start is not None:
            # Changes repeat. Complete blocks add the same displacement.
            blocks, rest = divmod(count - start, t - 1 - start)
            origin = history[start]
            end = history[-1]
            return tuple(x + blocks * (b - a)
                         for x, a, b in zip(history[start + rest], origin, end))
        changes[delta] = t - 1
        history.append(state)
        updated = [state, delta]
        for previous in levels[1:]:
            diff = tuple(map(sub, updated[-1], previous))
            if not any(diff):
                return _extrapolate(updated, count - t)
            updated.append(diff)
        levels = updated

    count -= d + 1
    if count <= d:
        for _ in range(count):
            for step in schedule:
                state = _step(state, step)
        return state

    # Compose in chronological order. Only selected powers act on the state.
    period = schedule[0]
    for step in schedule[1:]:
        period = _compose(step, period)
    while count:
        if count & 1:
            state = _step(state, period)
        count >>= 1
        if count:
            period = _compose(period, period)
    return state


def _scalar(x, schedule, count, tail):
    if count == 1:
        for ((scale, bias),) in schedule:
            x = scale*x + bias
    elif count:
        a, b = 1, 0
        for ((scale, bias),) in schedule:
            a, b = scale*a, scale*b + bias
        if a == 1:
            x += count*b
        elif a == 0:
            x = b
        elif a == -1:
            if count & 1:
                x = b - x
        elif a*x + b != x:
            power = a ** count
            x = power*x + b * ((power - 1) // (a - 1))
    for i in range(tail):
        scale, bias = schedule[i][0]
        x = scale*x + bias
    return (x,)


def advance(state, schedule, ticks):
    """Apply exactly ticks simultaneous updates, starting at schedule index zero."""
    if ticks == 0:
        return state
    count, tail = divmod(ticks, len(schedule))
    if len(state) == 1:
        return _scalar(state[0], schedule, count, tail)
    if count <= 3:
        for _ in range(count):
            for step in schedule:
                state = _step(state, step)
    else:
        state = _periods(state, schedule, count)
    for i in range(tail):
        state = _step(state, schedule[i])
    return tuple(state)
