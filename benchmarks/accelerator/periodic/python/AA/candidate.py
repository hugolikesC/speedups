"""Exact jumps through repeating affine updates."""

from itertools import repeat
from operator import add, mul, neg, sub


def _apply(step, state):
    # The shorter state ends each dot product before the bias column.
    return tuple(sum(map(mul, row, state), row[-1]) for row in step)


def _compose(after, before):
    """Return after(before(x)), keeping the bias as the last column."""
    result = []
    for row in after:
        total = None
        for c, source in zip(row, before):
            if not c:
                continue
            if c == 1:
                total = source if total is None else map(add, total, source)
            elif c == -1:
                total = map(neg, source) if total is None else map(sub, total, source)
            else:
                scaled = map(mul, source, repeat(c))
                total = scaled if total is None else map(add, total, scaled)
        if total is None:
            result.append(row)
        elif row[-1]:
            values = list(total)
            values[-1] += row[-1]
            result.append(tuple(values))
        else:
            result.append(tuple(total))
    return tuple(result)


def _power(state, step, n):
    """Apply selected binary powers directly to one vector."""
    while n:
        if n & 1:
            nxt = _apply(step, state)
            if nxt == state:
                return state
            state = nxt
        n >>= 1
        if n:
            square = _compose(step, step)
            if square == step:
                return _apply(step, state)
            step = square
    return state


def _jump(state, step, n):
    d = len(state)
    if d == 1:
        a, b = step[0]
        if a == 1:
            return (state[0] + n * b,)
        power = pow(a, n)
        return (power * state[0] + b * ((power - 1) // (a - 1)),)
    if n <= d:
        for _ in range(n):
            state = _apply(step, state)
        return state

    # For F(x) = A*x + b, differences and second differences both
    # evolve by multiplication by A. Equal second differences certify
    # a whole repeating sequence, including any drift in first differences.
    history = [state]
    seen = {}
    previous = None
    limit = min(n, 2 * d + 4)
    for j in range(1, limit + 1):
        nxt = _apply(step, state)
        if j == n or nxt == state:
            return nxt
        delta = tuple(map(sub, nxt, state))
        if previous is not None:
            if delta == previous:
                return tuple(x + (n - j) * v for x, v in zip(nxt, delta))
            second = tuple(map(sub, delta, previous))
            t = j - 2
            s = seen.get(second)
            if s is not None:
                width = t - s
                blocks, tail = divmod(n - s, width)
                # Each new block adds the same drift to every increment.
                times = width * blocks * (blocks - 1) // 2 + tail * blocks
                base = history[s]
                after = history[s + 1]
                end = history[t]
                partial = history[s + tail]
                return tuple(
                    partial[k] + blocks * (end[k] - base[k])
                    + times * (previous[k] - (after[k] - base[k]))
                    for k in range(d)
                )
            seen[second] = t
        history.append(nxt)
        state, previous = nxt, delta

    return _power(state, step, n - limit)


def advance(state, schedule, ticks):
    if not ticks:
        return state
    period = len(schedule)
    if ticks <= 4 or ticks <= 2 * period:
        for i in range(ticks):
            state = _apply(schedule[i % period], state)
        return state

    # Shorten only when the complete schedule is an exact repetition.
    for size in range(1, period // 2 + 1):
        if period % size == 0 and schedule[size] == schedule[0]:
            if schedule[:size] * (period // size) == schedule:
                period = size
                break

    cycles, tail = divmod(ticks, period)
    step = schedule[0]
    prefix = step if tail == 1 else None
    for i in range(1, period):
        step = _compose(schedule[i], step)
        if i + 1 == tail:
            prefix = step
    result = _jump(state, step, cycles)
    return _apply(prefix, result) if prefix is not None else result
