"""Advance an integer affine schedule without retaining past calls."""

from itertools import repeat
from operator import add, mul, sub


def _apply(state, step):
    # The shorter input to map stops before the offset in each row.
    return tuple(sum(map(mul, row, state), row[-1]) for row in step)


def _compose(after, before):
    """Compose two simultaneous updates, choosing a kernel for each outer row."""
    d = len(before)
    columns = None
    result = []
    for row in after:
        active = d - row.count(0) + (row[-1] == 0)
        if not active:
            result.append(row)
        elif active == 1:
            for i in range(d):
                if row[i]:
                    break
            src = before[i]
            if row[i] == 1:
                result.append(src if not row[-1] else src[:-1] + (src[-1] + row[-1],))
            else:
                values = list(map(mul, repeat(row[i]), src))
                values[-1] += row[-1]
                result.append(tuple(values))
        elif active <= 2 or 3 * active <= d:
            # A few nonzero coefficients select whole rows. Accumulate only
            # those rows, including the offsets they carry.
            combined = None
            for i in range(d):
                a = row[i]
                if a:
                    src = before[i]
                    if combined is None:
                        combined = src if a == 1 else map(mul, repeat(a), src)
                    elif a == 1:
                        combined = map(add, combined, src)
                    elif a == -1:
                        combined = map(sub, combined, src)
                    else:
                        combined = map(add, combined, map(mul, repeat(a), src))
            values = list(combined)
            values[-1] += row[-1]
            result.append(tuple(values))
        else:
            if columns is None:
                columns = tuple(zip(*before))
            values = [sum(map(mul, row, col)) for col in columns]
            values[-1] += row[-1]
            result.append(tuple(values))
    return tuple(result)


def _affine(x, scale, bias, n):
    """Iterate one scalar affine function using an exact geometric sum."""
    if scale == 1:
        return x + n * bias
    if not n or (scale - 1) * x + bias == 0:
        return x
    if not scale:
        return bias
    if scale == -1:
        return bias - x if n & 1 else x
    power = scale ** n
    return power * x + bias * ((power - 1) // (scale - 1))


def _routes(step):
    # Each output follows a single predecessor or terminates in a reset.
    # The count of zeros must exclude the affine offset.
    d = len(step)
    routes = []
    for i, row in enumerate(step):
        if d - row.count(0) + (row[-1] == 0) > 1:
            return None
        for j in range(d):
            if row[j]:
                routes.append((j, row[j], row[-1]))
                break
        else:
            routes.append((i, 0, row[-1]))
    return routes


def _follow(state, routes, n):
    answers = []
    for j in range(len(routes)):
        path = []
        seen = {}
        while j not in seen and len(path) < n:
            seen[j] = len(path)
            path.append(j)
            j = routes[j][0]
        if len(path) == n:
            x = state[j]
        else:
            start = seen[j]
            cycle = path[start:]
            turns, tail = divmod(n - start, len(cycle))
            # Apply the residual inner part, then whole cycles, then the
            # acyclic prefix. Function composition runs from right to left.
            x = state[cycle[tail]]
            for i in reversed(cycle[:tail]):
                _, a, b = routes[i]
                x = a * x + b
            scale, bias = 1, 0
            for i in reversed(cycle):
                _, a, b = routes[i]
                scale *= a
                bias = a * bias + b
            x = _affine(x, scale, bias, turns)
            path = path[:start]
        for i in reversed(path):
            _, a, b = routes[i]
            x = a * x + b
        answers.append(x)
    return tuple(answers)


def _series(state, step, n):
    # For F(x) = A x + b the forward differences after the first are
    # obtained by applying A - I. Stop only with an exact zero vector.
    delta = tuple(map(sub, _apply(state, step), state))
    terms = []
    for _ in state:
        if not any(delta):
            break
        terms.append(delta)
        delta = tuple(sum(map(mul, row, delta), -x) for row, x in zip(step, delta))
    if any(delta):
        return None
    return _extrapolate(state, terms, n, -1)


def _power(state, step, n):
    while n:
        if n > 4:
            routes = _routes(step)
            if routes is not None:
                return _follow(state, routes, n)
        # Trace d is a cheap hint for a polynomial trajectory, not a proof.
        # Squaring can reveal one even if the original update alternates.
        if n >= 64 and sum(row[i] for i, row in enumerate(step)) == len(state):
            predicted = _series(state, step, n)
            if predicted is not None:
                return predicted
        if n & 1:
            state = _apply(state, step)
        n >>= 1
        if n:
            square = _compose(step, step)
            if square == step:
                return _apply(state, step)
            step = square
    return state


def _extrapolate(state, differences, steps, direction):
    # Backward differences use C(steps + order - 1, order) for direction 1.
    # Forward differences use C(steps, order) for direction -1.
    result = list(state)
    factor = 1
    for order, delta in enumerate(differences, 1):
        factor = factor * (steps + direction * (order - 1)) // order
        for i, value in enumerate(delta):
            result[i] += factor * value
    return tuple(result)


def _periods(state, schedule, n):
    # A bounded probe catches shifts, polynomial counters and short cycles
    # without first constructing their full period transformation.
    history = []
    increments = {}
    differences = []
    for i in range(6):
        history.append(state)
        for step in schedule:
            state = _apply(state, step)
        if state == history[-1]:
            return state
        diff = tuple(map(sub, state, history[-1]))
        start = increments.get(diff)
        if start is not None:
            turns, rem = divmod(n - start, i - start)
            return tuple(x + turns * (b - a) for x, a, b in
                         zip(history[start + rem], history[start], history[i]))
        increments[diff] = i

        for j, previous in enumerate(differences):
            if diff == previous:
                # The next difference is now zero forever. Older, higher
                # differences can still contain a transient from a reset.
                return _extrapolate(state, differences[:j + 1], n - i - 1, 1)
            differences[j] = diff
            diff = tuple(map(sub, diff, previous))
        differences.append(diff)

    remaining = n - len(history)
    if remaining <= 4:
        for _ in range(remaining):
            for step in schedule:
                state = _apply(state, step)
        return state
    period = schedule[0]
    for step in schedule[1:]:
        period = _compose(step, period)
    return _power(state, period, remaining)


def advance(state, schedule, ticks):
    if not ticks:
        return state
    size = len(schedule)
    if ticks == 1:
        return _apply(state, schedule[0])
    cycles, rest = divmod(ticks, size)
    if len(state) == 1 and cycles:
        scale, bias = schedule[0][0]
        for step in schedule[1:]:
            a, b = step[0]
            scale, bias = a * scale, a * bias + b
        state = (_affine(state[0], scale, bias, cycles),)
    elif cycles <= 6:
        for _ in range(cycles):
            for step in schedule:
                state = _apply(state, step)
    else:
        state = _periods(state, schedule, cycles)
    for i in range(rest):
        state = _apply(state, schedule[i])
    return state
