"""Jump through an integer affine schedule using its orbit at period boundaries."""

from operator import mul, sub


def _walk(state, steps):
    """Use the previous vector for every row, then replace it all at once."""
    d = len(state)
    if d == 1:
        x = state[0]
        for ((a, b),) in steps:
            x = a * x + b
        return (x,)
    if d == 2:
        x, y = state
        for u, v in steps:
            x, y = u[0]*x + u[1]*y + u[2], v[0]*x + v[1]*y + v[2]
        return x, y
    if d == 3:
        for step in steps:
            x, y, z = state
            state = [a*x + b*y + c*z + k for a, b, c, k in step]
    elif d == 4:
        for step in steps:
            x, y, z, w = state
            state = [a*x + b*y + c*z + e*w + k for a, b, c, e, k in step]
    elif d == 5:
        for step in steps:
            x, y, z, w, u = state
            state = [a*x + b*y + c*z + e*w + f*u + k for a, b, c, e, f, k in step]
    elif d == 6:
        for step in steps:
            x, y, z, w, u, v = state
            state = [a*x + b*y + c*z + e*w + f*u + g*v + k
                     for a, b, c, e, f, g, k in step]
    else:
        for step in steps:
            state = [sum(map(mul, row, state), row[-1]) for row in step]
    return tuple(state)


def _extend(state, differences, steps):
    """Advance by Newton's backward formula after a vanishing difference."""
    result = list(state)
    weight = 1
    for k, vector in enumerate(differences, 1):
        weight = weight * (steps + k - 1) // k
        for j, x in enumerate(vector):
            result[j] += weight * x
    return tuple(result)


def _jump(states, i, j, target, changes=None):
    """First or second differences starting at i and j agree forever."""
    width = j - i
    cycles, tail = divmod(target - i, width)
    base = states[i + tail]
    if changes is None:
        return tuple(x + cycles * (b - a) for x, a, b in zip(base, states[i], states[j]))
    # A displacement over 'width' periods now changes by the same vector
    # per period. Sum those displacements at tail, tail + width, ...
    drift = cycles * tail + width * (cycles * (cycles - 1) // 2)
    return tuple(x + cycles * (b - a) + drift * (v - u)
                 for x, a, b, u, v in zip(base, states[i], states[j], changes[i], changes[j]))


def _rule(changes):
    """First linear dependence of increments, converted to a state recurrence."""
    d = len(changes[0])
    basis = []
    for i, delta in enumerate(changes):
        # Carry the same fraction-free row operations on an identity block.
        row = list(delta) + [0] * (d + 1)
        row[d + i] = 1
        previous = 1
        for col, pivot in basis:
            a, b = pivot[col], row[col]
            if b or a != previous:
                row = [(a*x - b*y) // previous for x, y in zip(row, pivot)]
            previous = a
        for col in range(d):
            if row[col]:
                basis.append((col, row))
                break
        else:
            # The monic dependence divides the period matrix's monic integer
            # characteristic polynomial. All normalized coefficients are integers.
            leading = row[d + i]
            c = [v // leading for v in row[d:d + i + 1]]
            # Substitute delta[j] = state[j+1] - state[j].
            return [c[0]] + [v - u for u, v in zip(c, c[1:])]


def _predict(states, rule, target):
    """Repeatedly double a shift, replacing high shifts by the recurrence."""
    k = len(rule)
    terms = [(i - k, c) for i, c in enumerate(rule) if c]
    # A weight vector expresses the same shift from every starting index.
    # Start at the longest binary prefix that still indexes a known state.
    bits = target.bit_length() - k.bit_length()
    if target >> bits >= k:
        bits += 1
    weights = [0] * k
    weights[target >> bits] = 1
    for bit in range(bits - 1, -1, -1):
        shift = (target >> bit) & 1
        doubled = [0] * (2 * k)
        for i, a in enumerate(weights):
            if a:
                start = i + shift
                doubled[start + i] += a * a
                twice = a + a
                for j in range(i):
                    doubled[start + j] += twice * weights[j]
        for i in range(2 * k - 1, k - 1, -1):
            a = doubled[i]
            if a:
                for offset, b in terms:
                    doubled[i + offset] += a * b
        weights = doubled[:k]
    return tuple(sum(map(mul, weights, field)) for field in zip(*states[:k]))


def _periods(state, schedule, count):
    if count <= 3:
        for _ in range(count):
            state = _walk(state, schedule)
        return state
    if len(state) == 1:
        a, b = 1, 0
        for ((scale, offset),) in schedule:
            a, b = scale * a, scale * b + offset
        if a == 1:
            return (state[0] + count * b,)
        if a * state[0] + b == state[0]:
            return state
        power = a ** count
        return (power * state[0] + b * ((power - 1) // (a - 1)),)

    # Pay for a history only after rejecting fixed points, two-cycles and
    # constant drift. All checks use complete states at the same phase.
    first = _walk(state, schedule)
    if first == state:
        return state
    second = _walk(first, schedule)
    if second == first:
        return first
    if second == state:
        return first if count & 1 else state
    u = tuple(map(sub, first, state))
    v = tuple(map(sub, second, first))
    if u == v:
        return tuple(x + count * dx for x, dx in zip(state, u))
    acceleration = tuple(map(sub, v, u))
    states = [state, first, second]
    changes = [u, v]
    seen = {u: 0, v: 1}
    accelerations = {acceleration: 0}
    diagonal = [v, acceleration]
    state = second
    for m in range(3, len(state) + 2):
        nxt = _walk(state, schedule)
        if m == count or nxt == state:
            return nxt
        if nxt in states:
            start = states.index(nxt)
            return states[start + (count - start) % (m - start)]

        delta = tuple(map(sub, nxt, state))
        start = seen.get(delta)
        if start is not None:
            return _jump(states, start, m - 1, count)
        seen[delta] = m - 1
        changes.append(delta)

        # The diagonal holds successive backward differences at the last
        # endpoint. Equal vectors certify a zero at the next order.
        acceleration = tuple(map(sub, delta, diagonal[0]))
        start = accelerations.get(acceleration)
        if start is not None:
            return _jump(states, start, m - 2, count, changes)
        accelerations[acceleration] = m - 2
        current = [delta, acceleration]
        for old in diagonal[1:]:
            if current[-1] == old:
                return _extend(nxt, current, count - m)
            current.append(tuple(map(sub, current[-1], old)))
        diagonal = current
        states.append(nxt)
        state = nxt

    # With only a few raw updates left, finish without finding a recurrence.
    remaining = count - len(changes)
    if remaining * len(schedule) <= len(state):
        for _ in range(remaining):
            state = _walk(state, schedule)
        return state
    return _predict(states, _rule(changes), count)


def advance(state, schedule, ticks):
    """Return the exact state after the requested number of individual steps."""
    if not ticks:
        return state
    if ticks <= len(schedule):
        return _walk(state, schedule[:ticks])
    periods, tail = divmod(ticks, len(schedule))
    state = _periods(state, schedule, periods)
    if tail:
        state = _walk(state, schedule[:tail])
    return state
