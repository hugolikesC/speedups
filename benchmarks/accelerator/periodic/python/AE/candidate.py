"""Jump through a periodic affine update using the orbit of its changes."""

from math import comb, gcd
from operator import add, mul, sub


def _apply(state, step):
    # map stops at the end of state, leaving the final column as the offset.
    return tuple(row[-1] + sum(map(mul, row, state)) for row in step)


def _propagate(change, schedule, outgoing):
    """Use outgoing edges for sparse changes and direct dots for broad ones."""
    width = len(change)
    for phase, step in enumerate(schedule):
        if change.count(0) * 2 <= width:
            change = [sum(map(mul, row, change)) for row in step]
        else:
            columns = outgoing[phase]
            if columns is None:
                columns = outgoing[phase] = [None] * width
            next_change = [0] * width
            for j, value in enumerate(change):
                if not value:
                    continue
                edges = columns[j]
                if edges is None:
                    edges = tuple((i, row[j]) for i, row in enumerate(step) if row[j])
                    columns[j] = edges
                for i, coefficient in edges:
                    next_change[i] += coefficient * value
            change = next_change
        if not any(change):
            return ()
    return tuple(change)


def _combine(vectors, weights):
    result = [0] * len(vectors[0])
    for v, scale in zip(vectors, weights):
        if scale:
            for j, x in enumerate(v):
                if x:
                    result[j] += scale * x
    return tuple(result)


def _relation(changes):
    """Find the first exact linear dependence by integer row elimination."""
    width = len(changes[0])
    pivots = [None] * width
    for k, vector in enumerate(changes):
        # The right half records the same operations on unit vectors.
        work = list(vector) + [0] * (width + 1)
        work[width + k] = 1
        for j in range(width):
            b = work[j]
            if not b:
                continue
            pivot = pivots[j]
            if pivot is None:
                pivots[j] = work
                break
            a = pivot[j]
            work = [a * x - b * y for x, y in zip(work, pivot)]
            divisor = gcd(*work)
            if divisor > 1:
                work = [x // divisor for x in work]
        else:
            # The minimal monic relation divides the monic integer
            # characteristic polynomial, hence has integer coefficients.
            relation = work[width:width + k + 1]
            lead = relation[-1]
            return [a // lead for a in relation]
    raise ArithmeticError("missing dependence")


def _weights(relation, periods):
    """Use the recurrence to express one distant state in terms of early ones."""
    # If p annihilates successive changes, (x-1)p annihilates states.
    # Replace every state of index m or later by its earlier linear combination.
    m = len(relation)
    if m == 2:
        ratio = -relation[0]
        total = periods if ratio == 1 else (ratio ** periods - 1) // (ratio - 1)
        return [1 - total, total]
    taps = [(i, a - b) for i, (a, b) in
            enumerate(zip(relation, [0] + relation)) if a != b]
    weights = [0, 1] + [0] * (m - 2)
    for bit in bin(periods)[3:]:
        offset = int(bit)
        square = [0] * (2 * m)
        for i, x in enumerate(weights):
            if x:
                square[2 * i + offset] += x * x
                twice = x + x
                for j in range(i):
                    if weights[j]:
                        square[i + j + offset] += twice * weights[j]
        for i in range(2 * m - 1, m - 1, -1):
            x = square[i]
            if x:
                start = i - m
                for j, a in taps:
                    square[start + j] += x * a
        weights = square[:m]
    return weights


def _periods(state, schedule, count):
    first = state
    for step in schedule:
        first = _apply(first, step)
    if first == state or count == 1:
        return first
    if count == 2:
        for step in schedule:
            first = _apply(first, step)
        return first

    change = tuple(map(sub, first, state))
    states = [state, first]
    changes = [change]
    recent = [change]
    seen = {change: 0}
    outgoing = [None] * len(schedule)
    inactive = None
    for j in range(1, len(state) + 1):
        # Consecutive boundary states pass through identical offsets.
        # Their difference therefore advances by the same linear map each time.
        change = _propagate(change, schedule, outgoing)
        if not change:
            return states[j]
        if change in seen:
            start = seen[change]
            turns, tail = divmod(count - start, j - start)
            drift = map(sub, states[j], states[start])
            return tuple(x + turns * y for x, y in zip(states[start + tail], drift))

        current = tuple(map(add, states[j], change))
        if j + 1 == count:
            return current

        # Every order of backward difference advances by that linear map too.
        # Once an order vanishes, sum the lower orders by the binomial identity.
        gap = change
        for k, previous in enumerate(recent):
            recent[k] = gap
            gap = tuple(map(sub, gap, previous))
            if not any(gap):
                remaining = count - j - 1
                weights = [1] + [comb(remaining + i, i + 1) for i in range(k + 1)]
                return _combine([current] + recent[:k + 1], weights)
        recent.append(gap)
        seen[change] = j
        states.append(current)
        changes.append(change)

        # A dependence is certain once samples outnumber coordinates
        # that have ever changed. No assumption about future edges is needed.
        if inactive is None:
            inactive = [i for i, x in enumerate(changes[0]) if not x]
        if inactive:
            inactive = [i for i in inactive if not change[i]]
            if j >= len(state) - len(inactive):
                break

    relation = _relation(changes)
    return _combine(states, _weights(relation, count))


def advance(state, schedule, ticks):
    """Return the exact simultaneous state after ticks individual updates."""
    if not ticks:
        return state
    count, tail = divmod(ticks, len(schedule))
    if len(state) == 1:
        x = state[0]
        if count:
            scale, offset = 1, 0
            for ((a, b),) in schedule:
                scale, offset = a * scale, a * offset + b
            if scale == 1:
                x += count * offset
            else:
                power = scale ** count
                x = power * x + (power - 1) // (scale - 1) * offset
        for i in range(tail):
            a, b = schedule[i][0]
            x = a * x + b
        return (x,)

    if count:
        state = _periods(state, schedule, count)
    for i in range(tail):
        state = _apply(state, schedule[i])
    return state
