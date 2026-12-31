"""Bounded whole-period probing followed by exact affine powering."""

from itertools import repeat
from operator import add, mul, neg, sub


def _apply(step, state):
    # Every output reads the same immutable input. The shorter state stops
    # map before it reaches the final, affine entry of each row.
    if len(state) == 2:
        x, y = state
        a, b = step
        return (a[0] * x + a[1] * y + a[2],
                b[0] * x + b[1] * y + b[2])
    if len(state) == 3:
        x, y, z = state
        a, b, c = step
        return (a[0] * x + a[1] * y + a[2] * z + a[3],
                b[0] * x + b[1] * y + b[2] * z + b[3],
                c[0] * x + c[1] * y + c[2] * z + c[3])
    return tuple(sum(map(mul, row, state), row[-1]) for row in step)


def _compose(after, before):
    # Form after(before(x)). Combining entire rows propagates their offsets
    # as well as their linear coefficients. Constant rows need no reduction.
    output = []
    for row in after:
        acc = None
        for j, scale in enumerate(row[:-1]):
            if not scale:
                continue
            source = before[j]
            if acc is None:
                if scale == 1:
                    acc = source
                elif scale == -1:
                    acc = tuple(map(neg, source))
                else:
                    acc = tuple(map(mul, source, repeat(scale)))
            elif scale == 1:
                acc = tuple(map(add, acc, source))
            elif scale == -1:
                acc = tuple(map(sub, acc, source))
            else:
                acc = tuple(map(add, acc, map(mul, source, repeat(scale))))
        if acc is None:
            acc = row
        elif row[-1]:
            acc = acc[:-1] + (acc[-1] + row[-1],)
        output.append(acc)
    return tuple(output)


def _power(state, schedule, periods):
    transform = schedule[0]
    for step in schedule[1:]:
        transform = _compose(step, transform)
    while periods > 2:
        if periods & 1:
            changed = _apply(transform, state)
            if changed == state:
                return state
            state = changed
        periods >>= 1
        square = _compose(transform, transform)
        if square == transform:
            return _apply(transform, state)
        transform = square
    for _ in range(periods):
        state = _apply(transform, state)
    return state


def _extend(back, degree, remaining):
    # The backward differences at the last sampled point determine every
    # later point once the next difference has vanished as a whole vector.
    answer = list(back[0])
    coefficient = 1
    for k in range(1, degree + 1):
        coefficient = coefficient * (remaining + k - 1) // k
        for j, delta in enumerate(back[k]):
            answer[j] += coefficient * delta
    return tuple(answer)


def _stride(history, periods):
    # A power of an affine map is itself affine. Test only samples at the
    # requested phase, newest first. If the two newest entries agree,
    # the next difference is the zero vector.
    last = len(history) - 1
    for stride in range(2, last // 2 + 1):
        end = last - (last - periods) % stride
        if end < 2 * stride:
            continue
        samples = history[end::-stride]
        back = []
        while len(samples) > 1:
            back.append(samples[0])
            if samples[0] == samples[1]:
                return _extend(back, len(back) - 1, (periods - end) // stride)
            if len(samples) == 2:
                break
            samples = [tuple(map(sub, a, b)) for a, b in zip(samples, samples[1:])]
    return None


def _periods(state, schedule, periods):
    # A fixed point, a two-cycle or a translation needs no history table.
    start = state
    for step in schedule:
        state = _apply(step, state)
    if state == start:
        return start
    first = state
    for step in schedule:
        state = _apply(step, state)
    if state == first:
        return first
    if state == start:
        return first if periods & 1 else start
    d1 = tuple(map(sub, first, start))
    d2 = tuple(map(sub, state, first))
    if d1 == d2:
        return tuple(a + periods * b for a, b in zip(start, d1))

    back = [state, d2, tuple(map(sub, d2, d1))]
    history = [start, first, state]
    seen = {d1: 1, d2: 2}
    limit = min(periods, max(6, len(state) + 1))
    for elapsed in range(3, limit + 1):
        previous = state
        for step in schedule:
            state = _apply(step, state)
        if elapsed == periods or state == previous:
            return state
        if state == history[0]:
            return history[periods % elapsed]

        delta = tuple(map(sub, state, previous))
        if delta == back[1]:
            return tuple(a + (periods - elapsed) * b for a, b in zip(state, delta))

        # Increments evolve by the linear part of the period transform.
        # Repeating one proves the intervening increments will repeat too.
        prior = seen.get(delta)
        if prior is not None:
            copies, tail = divmod(periods - prior, elapsed - prior)
            base = history[prior + tail]
            return tuple(c + copies * (b - a) for a, b, c in zip(history[prior], state, base))
        seen[delta] = elapsed
        history.append(state)

        back[0] = state
        for k in range(1, elapsed):
            old = back[k]
            back[k] = delta
            if k > 1 and delta == old:
                return _extend(back, k, periods - elapsed)
            delta = tuple(map(sub, delta, old))
        back.append(delta)

    remaining = periods - limit
    if remaining <= 2:
        for _ in range(remaining):
            for step in schedule:
                state = _apply(step, state)
        return state
    projected = _stride(history, periods)
    if projected is not None:
        return projected
    return _power(state, schedule, remaining)


def _scalar(value, schedule, periods, tail):
    if periods:
        factor, offset = 1, 0
        for step in schedule:
            a, b = step[0]
            factor, offset = a * factor, a * offset + b
        if periods == 1:
            value = factor * value + offset
        elif factor == 1:
            value += periods * offset
        elif factor == 0:
            value = offset
        elif factor == -1:
            if periods & 1:
                value = offset - value
        else:
            power = pow(factor, periods)
            value = power * value + offset * ((power - 1) // (factor - 1))
    for i in range(tail):
        a, b = schedule[i][0]
        value = a * value + b
    return (value,)


def advance(state, schedule, ticks):
    """Run ticks individual steps from the first schedule position."""
    if not ticks:
        return state
    if ticks == 1:
        if len(state) == 1:
            a, b = schedule[0][0]
            return (a * state[0] + b,)
        return _apply(schedule[0], state)
    periods, tail = divmod(ticks, len(schedule))
    if len(state) == 1:
        return _scalar(state[0], schedule, periods, tail)
    if periods <= 3 or ticks <= 6:
        for _ in range(periods):
            for step in schedule:
                state = _apply(step, state)
    else:
        state = _periods(state, schedule, periods)
    for i in range(tail):
        state = _apply(schedule[i], state)
    return state
