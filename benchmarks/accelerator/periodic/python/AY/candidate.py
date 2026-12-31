"""Advance an exact integer state through a repeated affine schedule."""

from itertools import repeat
from math import comb
from operator import add, mul, neg, sub


def _apply(step, state):
    # The shorter state stops map before the final column of offsets.
    return tuple(sum(map(mul, row, state), row[-1]) for row in step)


def _compose(after, before):
    """Substitute the earlier outputs into the later rows."""
    n = len(after)
    rows = []
    columns = None
    for row in after:
        bias = row[-1]
        active = n - row.count(0) + (bias == 0)
        if not active:
            rows.append(row)
            continue
        if active == 1 and 1 in row and (source_index := row.index(1)) < n:
            combined = before[source_index]
        elif n >= 5 and active * 2 > n:
            if columns is None:
                columns = tuple(zip(*before))
            combined = tuple(sum(map(mul, row, col)) for col in columns)
        else:
            combined = None
            for i, weight in enumerate(row[:-1]):
                if not weight:
                    continue
                source = before[i]
                if weight == 1:
                    combined = source if combined is None else tuple(map(add, combined, source))
                elif weight == -1:
                    if combined is None:
                        combined = tuple(map(neg, source))
                    else:
                        combined = tuple(map(sub, combined, source))
                else:
                    scaled = map(mul, source, repeat(weight))
                    combined = tuple(scaled if combined is None else map(add, combined, scaled))
        if bias:
            combined = combined[:-1] + (combined[-1] + bias,)
        rows.append(combined)
    return tuple(rows)


def _scalar(value, schedule, cycles, tail):
    # Accumulate the final prefix from its last output back to its input.
    a, b = 1, 0
    for i in range(tail - 1, -1, -1):
        c, offset = schedule[i][0]
        a, b = a * c, b + a * offset
    value = a * value + b
    if not cycles or not a:
        return (value,)
    for i in range(len(schedule) - 1, tail - 1, -1):
        c, offset = schedule[i][0]
        a, b = a * c, b + a * offset
    if a == 1:
        return (value + cycles * b,)
    power = pow(a, cycles)
    return (power * value + ((power - 1) // (a - 1)) * b,)


def _shift(state, multiple, delta):
    return tuple(map(add, state, map(mul, repeat(multiple), delta)))


def _drift(history, start, end, target, order):
    """A repeated first or second difference determines every later block."""
    period = end - start
    blocks, offset = divmod(target - start, period)
    change = tuple(map(sub, history[end], history[start]))
    answer = _shift(history[start + offset], blocks, change)
    if order == 2:
        # Moving the block start forward by one adds the same vector each time.
        next_change = map(sub, history[end + 1], history[start + 1])
        slope = tuple(map(sub, next_change, change))
        answer = _shift(answer, blocks * offset + period * comb(blocks, 2), slope)
    return answer


def _jump(state, step, cycles):
    # Settle fixed states and uniform motion before allocating any history.
    first = _apply(step, state)
    if first == state:
        return state
    second = _apply(step, first)
    if second == first:
        return first
    if second == state:
        return first if cycles & 1 else state
    initial = tuple(map(sub, first, state))
    latest = tuple(map(sub, second, first))
    if initial == latest:
        return _shift(state, cycles, initial)

    n = len(state)
    bend = tuple(map(sub, latest, initial))
    history = [state, first, second]
    levels = [latest, bend]
    seen = ({initial: 0, latest: 1}, {bend: 0})
    state = second
    # All positive-order differences advance by the same linear part.
    # Bound the probe independently of the requested number of cycles.
    for t in range(3, min(cycles, 2 * n + 2) + 1):
        following = _apply(step, state)
        if t == cycles or following == state:
            return following
        diff = tuple(map(sub, following, state))
        for k in range(1, min(n, t) + 1):
            if k <= 2:
                records = seen[k - 1]
                earlier = records.get(diff)
                if earlier is not None:
                    return _drift(history, earlier, t - k, cycles, k)
                records[diff] = t - k
            if k == t:
                levels.append(diff)
                break
            old = levels[k - 1]
            if diff == old:
                # The next difference has vanished. Extrapolate from the
                # backward differences at the latest observed state.
                steps = cycles - t
                for j in range(1, k + 1):
                    following = _shift(following, comb(steps + j - 1, j), levels[j - 1])
                return following
            levels[k - 1] = diff
            diff = tuple(map(sub, diff, old))
        state = following
        history.append(state)

    remaining = cycles - t
    while remaining:
        if remaining & 1:
            following = _apply(step, state)
            if following == state:
                return state
            state = following
        remaining >>= 1
        if remaining:
            step = _compose(step, step)
    return state


def advance(state, schedule, ticks):
    """Return the simultaneous state after exactly ticks individual updates."""
    if not ticks:
        return state
    if ticks == 1:
        return _apply(schedule[0], state)
    size = len(schedule)
    cycles, tail = divmod(ticks, size)
    if len(state) == 1:
        return _scalar(state[0], schedule, cycles, tail)
    if cycles <= 3 or ticks <= 6:
        for _ in range(cycles):
            for step in schedule:
                state = _apply(step, state)
        for i in range(tail):
            state = _apply(schedule[i], state)
        return state

    # With prefix R and suffix T, the time-ordered answer is R (T R)^cycles.
    # Use (R T)^cycles R instead. The prefix is built exactly once.
    if tail:
        period = schedule[tail - 1]
        for i in range(tail - 2, -1, -1):
            period = _compose(period, schedule[i])
        state = _apply(period, state)
        if not any(any(row[:-1]) for row in period):
            return state
        last = size - 1
    else:
        period = schedule[-1]
        last = size - 2
    for i in range(last, tail - 1, -1):
        period = _compose(period, schedule[i])
    return _jump(state, period, cycles)
