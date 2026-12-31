"""Jump through a periodic affine schedule using whole-cycle changes."""

from math import comb, gcd
from operator import add, mul, sub


def _run(state, steps):
    for step in steps:
        # map stops at the end of state, before the row's offset.
        state = tuple(row[-1] + sum(map(mul, row, state)) for row in step)
    return state


def _relation(changes):
    # Eliminate whole-cycle changes in order, tracking each linear
    # combination in the identity columns appended to the right.
    dimension = len(changes[0])
    basis = []
    for k, change in enumerate(changes):
        row = list(change) + [0] * len(changes)
        row[dimension + k] = 1
        for column, previous in basis:
            b = row[column]
            if b:
                a = previous[column]
                common = gcd(a, b)
                a //= common
                b //= common
                row = [a * x - b * y for x, y in zip(row, previous)]
                divisor = gcd(*row)
                if divisor > 1:
                    row = [x // divisor for x in row]
        for i in range(dimension):
            if row[i]:
                basis.append((i, row))
                break
        else:
            # The first dependence is the minimal polynomial on this
            # vector. Its monic form divides the monic integer characteristic
            # polynomial, hence its coefficients are integers.
            leading = row[dimension + k]
            return tuple(-x // leading for x in row[dimension:dimension + k])


def _series(relation, n):
    # Represent S_n(t) = 1 + ... + t**(n-1) in degrees below r.
    # S_2k = 2 S_k + (t - 1) S_k**2 and S_(2k+1) = 1 + t S_2k.
    r = len(relation)
    terms = [(i, x) for i, x in enumerate(relation) if x]
    bits = n.bit_length() - r.bit_length()
    if n >> bits > r:
        bits += 1
    series = [1] * (n >> bits)
    for bit in range(bits - 1, -1, -1):
        square = [0] * (2 * len(series) - 1)
        for j, x in enumerate(series):
            if x:
                square[2 * j] += x * x
                twice = x + x
                for i in range(j):
                    square[i + j] += twice * series[i]
        doubled = [0] + square
        for i, x in enumerate(square):
            doubled[i] -= x
        for i, x in enumerate(series):
            doubled[i] += x + x
        if n >> bit & 1:
            doubled.insert(0, 1)
        while len(doubled) > r:
            high = doubled.pop()
            if high:
                start = len(doubled) - r
                for i, c in terms:
                    doubled[start + i] += c * high
        series = doubled
    return series


def _polynomial(history, changes, n):
    # If the d-th difference of the changes is zero, applying the same
    # linear map keeps it zero. The states are then polynomial of degree
    # at most d. Interpolate their first d+1 samples at n with integer
    # Lagrange weights for consecutive sample positions 0 through d.
    d = len(changes) - 1
    test = tuple((-1 if i & 1 else 1) * comb(d, i) for i in range(d + 1))
    if any(sum(map(mul, test, values)) for values in zip(*changes)):
        return None
    weights = tuple((-1 if (d - i) & 1 else 1) * comb(n, i) * comb(n - i - 1, d - i)
                    for i in range(d + 1))
    return tuple(sum(map(mul, weights, values)) for values in zip(*history[:-1]))


def _cycles(state, schedule, count):
    after = _run(state, schedule)
    if after == state:
        return state
    change = tuple(map(sub, after, state))
    history = [state, after]
    changes = [change]
    seen = {change: 0}
    previous_delta = None
    for k in range(1, min(count, len(state) + 1)):
        # F(x)-F(y) follows the schedule with all offsets removed.
        for step in schedule:
            change = tuple(sum(map(mul, row, change)) for row in step)
        current = history[-1]
        if change == changes[-1]:
            left = count - k
            return tuple(x + left * d for x, d in zip(current, change))
        if not any(change):
            return current
        start = seen.get(change)
        if start is not None:
            copies, tail = divmod(count - start, k - start)
            return tuple(t + copies * (x - y) for t, x, y in
                         zip(history[start + tail], current, history[start]))
        # Consecutive equal second differences are fixed by the
        # linear map. Integrate the resulting arithmetic progression.
        delta = tuple(map(sub, change, changes[-1]))
        if delta == previous_delta:
            left = count - k
            pairs = left * (left - 1) // 2
            return tuple(x + left * d + pairs * e for x, d, e in
                         zip(current, change, delta))
        previous_delta = delta
        seen[change] = k
        changes.append(change)
        history.append(tuple(map(add, current, change)))

    # Finish a short remainder without setting up a recurrence.
    if count <= len(changes) + 2:
        current = history[-1]
        for _ in range(count - len(changes)):
            current = _run(current, schedule)
        return current

    if len(state) >= 3:
        polynomial = _polynomial(history, changes, count)
        if polynomial is not None:
            return polynomial

    # In d dimensions the first d+1 changes must be dependent.
    relation = _relation(changes)
    weights = _series(relation, count)
    result = list(state)
    for weight, vector in zip(weights, changes):
        if weight:
            for i, value in enumerate(vector):
                result[i] += weight * value
    return tuple(result)


def advance(state, schedule, ticks):
    """Return the exact state after ticks individual simultaneous updates."""
    if not ticks:
        return state
    count, tail = divmod(ticks, len(schedule))
    if len(state) == 1:
        x = state[0]
        if count == 1:
            for ((factor, offset),) in schedule:
                x = factor * x + offset
        elif count:
            a, b = 1, 0
            for ((factor, offset),) in schedule:
                a, b = factor * a, factor * b + offset
            if a == 1:
                x += count * b
            elif a == 0:
                x = b
            elif a == -1:
                if count & 1:
                    x = b - x
            else:
                power = pow(a, count)
                x = power * x + b * ((power - 1) // (a - 1))
        for ((factor, offset),) in schedule[:tail]:
            x = factor * x + offset
        return (x,)

    if count <= 3:
        for _ in range(count):
            state = _run(state, schedule)
    else:
        state = _cycles(state, schedule, count)
    return _run(state, schedule[:tail]) if tail else state
