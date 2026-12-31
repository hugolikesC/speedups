"""Exact scheduled affine updates with separate linear rows and offsets."""

from itertools import cycle, islice
from operator import mul, sub


def _direct(state, steps):
    for step in steps:
        # map stops at the end of state, before the offset in each row.
        state = tuple(sum(map(mul, row, state), row[-1]) for row in step)
    return state


def _split(step):
    rows = tuple(tuple((j, c) for j, c in enumerate(row[:-1]) if c) for row in step)
    return rows, tuple(row[-1] for row in step)


def _compose(after, before):
    """(A, b) following (C, d) gives (AC, Ad + b)."""
    a, b = after
    c, d = before
    rows, offsets = [], []
    for terms, shift in zip(a, b):
        if not terms:
            row = ()
        elif len(terms) == 1:
            # A copy, permutation or scaling can reuse a whole sparse row.
            i, factor = terms[0]
            shift += factor * d[i]
            row = c[i] if factor == 1 else tuple((j, factor * v) for j, v in c[i])
        else:
            sums = [0] * len(c)
            for i, factor in terms:
                shift += factor * d[i]
                for j, value in c[i]:
                    sums[j] += factor * value
            row = tuple((j, v) for j, v in enumerate(sums) if v)
        rows.append(row)
        offsets.append(shift)
    return tuple(rows), tuple(offsets)


def _apply(transform, state):
    rows, offsets = transform
    out = []
    for terms, value in zip(rows, offsets):
        for i, factor in terms:
            value += factor * state[i]
        out.append(value)
    return tuple(out)


def _period(schedule):
    transform = _split(schedule[0])
    for step in schedule[1:]:
        transform = _compose(_split(step), transform)
    return transform


def _jump(state, differences, degree, remaining):
    """Extend a certified polynomial using backward differences at state."""
    result = list(state)
    weight = 1
    for k in range(1, degree + 1):
        weight = weight * (remaining + k - 1) // k
        for j, value in enumerate(differences[k - 1]):
            result[j] += weight * value
    return tuple(result)


def _periods(state, schedule, count):
    limit = min(count, len(state) + 1)
    transform = None
    # Successive increments obey delta[t+1] = A delta[t]. Therefore an
    # equal increment certifies repetition even while the state drifts.
    seen = {}
    states = [state]
    differences = []
    for step in range(1, limit + 1):
        # Three literal periods can already certify quadratic growth or
        # linear growth following one reset. Delay building the matrix.
        if step == 4 and count - 3 > len(state):
            transform = _period(schedule)
        new = _direct(state, schedule) if transform is None else _apply(transform, state)
        if step == count or new == state:
            return new
        change = tuple(map(sub, new, state))
        previous = seen.get(change)
        if previous is not None:
            copies, tail = divmod(count - previous, step - previous)
            origin = states[previous]
            base = states[previous + tail]
            return tuple(x + copies * (y - z) for x, y, z in zip(base, new, origin))
        seen[change] = step
        states.append(new)
        state = new

        # Each higher difference also advances by A. A zero difference
        # remains zero, including after a transient reset.
        for i, old in enumerate(differences):
            differences[i] = change
            if old == change:
                return _jump(state, differences, i + 1, count - step)
            change = tuple(map(sub, change, old))
        differences.append(change)

    count -= limit
    if transform is None:
        if count <= 3:
            return _direct(state, islice(cycle(schedule), count * len(schedule)))
        transform = _period(schedule)
    while count > 3:
        doubled = _compose(transform, transform)
        if doubled[0] == transform[0]:
            # A squared equals A, so every step after the first adds Ab.
            first = _apply(transform, state)
            return tuple(x + (count - 1) * (c - b)
                         for x, c, b in zip(first, doubled[1], transform[1]))
        if count & 1:
            state = _apply(transform, state)
        transform = doubled
        count >>= 1
    for _ in range(count):
        state = _apply(transform, state)
    return state


def advance(state, schedule, ticks):
    if not ticks:
        return state
    periods, tail = divmod(ticks, len(schedule))
    if periods <= 3 or ticks <= len(state):
        return _direct(state, islice(cycle(schedule), ticks))

    if len(state) == 1:
        a, b = 1, 0
        for step in schedule:
            scale, offset = step[0]
            a, b = scale * a, scale * b + offset
        x = state[0]
        if a == 1:
            x += periods * b
        elif a * x + b != x:
            power = pow(a, periods)
            x = power * x + b * ((power - 1) // (a - 1))
        state = (x,)
    else:
        state = _periods(state, schedule, periods)
    return _direct(state, schedule[:tail]) if tail else state
