"""Exact affine schedules with sparse powers and short certified jumps."""

from math import comb
from operator import mul, sub


def _run(state, steps):
    for step in steps:
        # map stops at the end of state, just before the offset in each row.
        state = tuple(sum(map(mul, row, state), row[-1]) for row in step)
    return state


def _jump(state, schedule, n):
    """Check up to three forward differences for an exact scalar recurrence."""
    first = _run(state, schedule)
    if first == state:
        return state
    delta = tuple(map(sub, first, state))
    earlier = []
    for order in range(1, min(3, len(state)) + 1):
        # If a whole period is P(x) = A x + b, its action on a difference
        # is exactly A. The next higher difference is (A - I) delta.
        moved = delta
        for step in schedule:
            moved = tuple(sum(map(mul, row, moved)) for row in step)
        if moved == delta:
            if order == 1:
                return tuple(x + n * v for x, v in zip(state, delta))
            factor = comb(n, order)
        elif order == 1 and not any(moved):
            return first
        else:
            for i, v in enumerate(delta):
                if v:
                    ratio = moved[i] // v
                    break
            if any(y != ratio * x for x, y in zip(delta, moved)):
                earlier.append(delta)
                delta = tuple(map(sub, moved, delta))
                continue
            # All higher differences now multiply by h = ratio - 1.
            # The binomial theorem sums their entire tail by exact division.
            h = ratio - 1
            prefix = sum(comb(n, j) * h**j for j in range(order))
            factor = (ratio**n - prefix) // h**order

        result = [x + factor * v for x, v in zip(state, delta)]
        for j, prior in enumerate(earlier, 1):
            count = comb(n, j)
            for i, v in enumerate(prior):
                result[i] += count * v
        return tuple(result)
    return None


def _pack(step):
    return tuple((row[-1], tuple((j, c) for j, c in enumerate(row[:-1]) if c))
                 for row in step)


def _compose(outer, inner):
    """Substitute inner's rows into outer, preserving the order of steps."""
    result = []
    for row in outer:
        bias, terms = row
        if not terms:
            result.append(row)
            continue
        if len(terms) == 1:
            i, c = terms[0]
            offset, source = inner[i]
            if c == 1:
                result.append(inner[i] if not bias else (bias + offset, source))
            else:
                result.append((bias + c * offset, tuple((j, c * v) for j, v in source)))
            continue

        # The scratch array also combines all paths to the same input.
        values = [0] * len(inner)
        for i, c in terms:
            offset, source = inner[i]
            if c == 1:
                bias += offset
                for j, v in source:
                    values[j] += v
            elif c == -1:
                bias -= offset
                for j, v in source:
                    values[j] -= v
            else:
                bias += c * offset
                for j, v in source:
                    values[j] += c * v
        result.append((bias, tuple((j, v) for j, v in enumerate(values) if v)))
    return tuple(result)


def _apply(matrix, state):
    output = []
    for total, terms in matrix:
        for j, c in terms:
            total += state[j] if c == 1 else c * state[j]
        output.append(total)
    return tuple(output)


def _repeat(x, a, b, n):
    if a == 1:
        return x + n * b
    if a == -1:
        return b - x if n & 1 else x
    power = a**n
    return power * x + ((power - 1) // (a - 1)) * b


def _routes(matrix, state, n):
    """Each output follows one chain of dependencies to a reset or cycle."""
    output = []
    for start, (bias, terms) in enumerate(matrix):
        if not terms:
            output.append(bias)
            continue
        if terms[0][0] == start:
            output.append(_repeat(state[start], terms[0][1], bias, n))
            continue
        seen = {}
        path = []
        i = start
        while len(path) < n and i not in seen and matrix[i][1]:
            seen[i] = len(path)
            path.append(i)
            i = matrix[i][1][0][0]
        if len(path) == n:
            x = state[i]
        elif not matrix[i][1]:
            x = matrix[i][0]
        else:
            begin = seen[i]
            cycles, tail = divmod(n - begin, len(path) - begin)
            # The first dependency is the outermost scalar map. Compose
            # around the cycle once, remembering its partial application.
            a, b = 1, 0
            x = state[i]
            for k in range(begin, len(path)):
                offset, source = matrix[path[k]]
                j, c = source[0]
                b += a * offset
                a *= c
                if k + 1 == begin + tail:
                    x = a * state[j] + b
            x = _repeat(x, a, b, cycles)
            del path[begin:]
        for i in reversed(path):
            offset, source = matrix[i]
            x = source[0][1] * x + offset
        output.append(x)
    return tuple(output)


def _power(state, matrix, n):
    while n > 1:
        if all(len(terms) <= 1 for _, terms in matrix):
            return _routes(matrix, state, n)
        square = _compose(matrix, matrix)
        if all(u[1] == v[1] for u, v in zip(matrix, square)):
            # M^2(x) - M(x) is constant for every input. Taking x = M^j(s)
            # proves that all increments after the first equal this offset.
            first = _apply(matrix, state)
            return tuple(x + (n - 1) * (v[0] - u[0])
                         for x, u, v in zip(first, matrix, square))
        if n & 1:
            state = _apply(matrix, state)
        n >>= 1
        matrix = square
    return _apply(matrix, state)


def advance(state, schedule, ticks):
    if not ticks:
        return state
    if ticks <= len(schedule):
        return _run(state, schedule[:ticks])
    periods, tail = divmod(ticks, len(schedule))
    if periods <= 4:
        for _ in range(periods):
            state = _run(state, schedule)
        result = state
    else:
        result = _jump(state, schedule, periods)
        if result is None:
            matrix = _pack(schedule[0])
            for i in range(1, len(schedule)):
                matrix = _compose(_pack(schedule[i]), matrix)
            result = _power(state, matrix, periods)
    return _run(result, schedule[:tail]) if tail else result
