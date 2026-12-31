"""Jump through a periodic sequence of simultaneous affine updates."""

from itertools import repeat
from operator import add, mul, neg, sub


def _apply(step, state):
    # The shorter operand ends the dot product before the offset column.
    return tuple(sum(map(mul, row, state), row[-1]) for row in step)


def _compose(later, earlier):
    """Return later(earlier(x)) without a homogeneous bottom row."""
    result = []
    columns = None
    size = len(earlier)
    for i, row in enumerate(later):
        offset = row[-1]
        zeros = row.count(0) - (offset == 0)
        if zeros == size:
            result.append(row)
            continue
        if zeros == size - 1 and row[i] == 1:
            source = earlier[i]
            result.append(source[:-1] + (source[-1] + offset,) if offset else source)
            continue
        if size >= 5 and zeros * 2 < size:
            if columns is None:
                columns = tuple(zip(*earlier))
            values = [sum(map(mul, row, column)) for column in columns]
            values[-1] += offset
            result.append(tuple(values))
            continue

        # Sparse rows only need the earlier outputs they actually read.
        combined = None
        for scale, source in zip(row, earlier):
            if not scale:
                continue
            if scale == -1:
                combined = map(neg, source) if combined is None else map(sub, combined, source)
                continue
            term = source if scale == 1 else map(mul, repeat(scale), source)
            combined = term if combined is None else map(add, combined, term)
        if offset:
            values = list(combined)
            values[-1] += offset
            result.append(tuple(values))
        else:
            result.append(tuple(combined))
    return tuple(result)


def _scalar(x, scale, offset, count):
    if scale == 1:
        return x + count * offset
    power = scale ** count
    return power * x + ((power - 1) // (scale - 1)) * offset


def _links(step):
    """Compact a transform in which each output reads at most one input."""
    size = len(step)
    links = []
    for i, row in enumerate(step):
        zeros = row.count(0) - (row[-1] == 0)
        if zeros < size - 1:
            return None
        if zeros == size:
            links.append((i, 0, row[-1]))
        elif row[i]:
            links.append((i, row[i], row[-1]))
        else:
            for j, scale in enumerate(row):
                if scale:
                    links.append((j, scale, row[-1]))
                    break
    return links


def _lift_links(state, links, count):
    while count:
        if all(i == j for i, (j, _, _) in enumerate(links)):
            return tuple(_scalar(state[j], a, b, count) for j, a, b in links)
        if count & 1:
            state = tuple(a * state[j] + b for j, a, b in links)
        count >>= 1
        if count:
            square = []
            for i, (j, a, b) in enumerate(links):
                k, c, d = links[j]
                scale = a * c
                square.append((k if scale else i, scale, b + a * d))
            if square == links:
                return tuple(a * state[j] + b for j, a, b in links)
            links = square
    return state


def _trend(step, state, count):
    """Use Newton differences only when the next difference is exactly zero."""
    # One initial application absorbs an overwritten starting field.
    base = _apply(step, state)
    if base == state:
        return state
    delta = tuple(map(sub, _apply(step, base), base))
    terms = []
    for _ in state:
        if not any(delta):
            break
        terms.append(delta)
        # For F(x) = Ax + b, higher differences multiply by A - I.
        delta = tuple(sum(map(mul, row, delta), -v) for row, v in zip(step, delta))
    if any(delta):
        return None

    result = list(base)
    weight = 1
    for k, term in enumerate(terms, 1):
        weight = weight * (count - k) // k
        for i, v in enumerate(term):
            result[i] += weight * v
    return tuple(result)


def _jump(step, state, count):
    small = 2 * len(state) + 2
    if count <= small:
        for _ in range(count):
            state = _apply(step, state)
        return state

    # Squaring can remove an alternating sign or a coupling. Try the exact
    # shortcuts on both the original power and its first square.
    probes = 2
    while count:
        if probes and count > small:
            probes -= 1
            links = _links(step)
            if links is not None:
                return _lift_links(state, links, count)
            predicted = _trend(step, state, count)
            if predicted is not None:
                return predicted

        # Square just the period map. Set bits act on the vector immediately.
        if count & 1:
            next_state = _apply(step, state)
            if next_state == state:
                return state
            state = next_state
        count >>= 1
        if count:
            square = _compose(step, step)
            if square == step:
                return _apply(step, state)
            step = square
    return state


def _periods(state, schedule, count):
    # A complete reset in the last full period erases all preceding work.
    width = len(state)
    for i in range(len(schedule) - 1, -1, -1):
        step = schedule[i]
        first = step[0]
        if first.count(0) != width + (first[-1] == 0):
            continue
        if all(row.count(0) == width + (row[-1] == 0) for row in step):
            state = tuple(row[-1] for row in step)
            for later in schedule[i + 1:]:
                state = _apply(later, state)
            return state

    period = schedule[0]
    for step in schedule[1:]:
        period = _compose(step, period)
    return _jump(period, state, count)


def advance(state, schedule, ticks):
    """Return the state after exactly ticks individual updates."""
    if not ticks:
        return state
    if ticks == 1:
        return _apply(schedule[0], state)
    count, tail = divmod(ticks, len(schedule))
    if len(state) == 1:
        value = state[0]
        if count == 1:
            for ((a, b),) in schedule:
                value = a * value + b
        elif count:
            scale, offset = 1, 0
            for ((a, b),) in schedule:
                scale, offset = a * scale, a * offset + b
            value = _scalar(value, scale, offset, count)
        for ((a, b),) in schedule[:tail]:
            value = a * value + b
        return (value,)

    if count <= 2 or ticks <= len(state):
        for _ in range(count):
            for step in schedule:
                state = _apply(step, state)
    else:
        state = _periods(state, schedule, count)
    for step in schedule[:tail]:
        state = _apply(step, state)
    return state
