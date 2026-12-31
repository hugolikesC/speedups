"""Exact jumps over a repeating schedule of simultaneous affine updates."""


def _run(state, steps):
    """Straight arithmetic on short runs, with no callbacks in the dot products."""
    n = len(state)
    if n == 1:
        x = state[0]
        for ((a, b),) in steps:
            x = a * x + b
        return (x,)
    if n == 2:
        x, y = state
        for (a, b, p), (c, d, q) in steps:
            x, y = a*x + b*y + p, c*x + d*y + q
        return x, y
    if n == 3:
        x, y, z = state
        for (a, b, c, p), (d, e, f, q), (g, h, i, r) in steps:
            x, y, z = a*x + b*y + c*z + p, d*x + e*y + f*z + q, g*x + h*y + i*z + r
        return x, y, z
    if n == 4:
        for matrix in steps:
            w, x, y, z = state
            state = [a*w + b*x + c*y + d*z + t for a, b, c, d, t in matrix]
    elif n == 5:
        for matrix in steps:
            v, w, x, y, z = state
            state = [a*v + b*w + c*x + d*y + e*z + t for a, b, c, d, e, t in matrix]
    elif n == 6:
        for matrix in steps:
            u, v, w, x, y, z = state
            state = [a*u + b*v + c*w + d*x + e*y + f*z + t
                     for a, b, c, d, e, f, t in matrix]
    elif n == 7:
        for matrix in steps:
            s, u, v, w, x, y, z = state
            state = [a*s + b*u + c*v + d*w + e*x + f*y + g*z + t
                     for a, b, c, d, e, f, g, t in matrix]
    elif n == 8:
        for matrix in steps:
            r, s, u, v, w, x, y, z = state
            state = [a*r + b*s + c*u + d*v + e*w + f*x + g*y + h*z + t
                     for a, b, c, d, e, f, g, h, t in matrix]
    else:
        indices = range(n)
        for matrix in steps:
            result = [0] * n
            for i in indices:
                row = matrix[i]
                total = row[n]
                for j in indices:
                    weight = row[j]
                    if weight:
                        total += weight * state[j]
                result[i] = total
            state = result
    return tuple(state)


def _compose(outer, inner):
    """Return outer after inner. The last column carries the offsets."""
    n = len(outer)
    if n == 2:
        (a, b, p), (c, d, q) = inner
        return [(x*a + y*c, x*b + y*d, t + x*p + y*q) for x, y, t in outer]
    if n == 3:
        (a, b, c, p), (d, e, f, q), (g, h, i, r) = inner
        return [(x*a + y*d + z*g, x*b + y*e + z*h, x*c + y*f + z*i, t + x*p + y*q + z*r)
                for x, y, z, t in outer]
    if n == 4:
        columns = tuple(zip(*inner))
        result = []
        for a, b, c, d, t in outer:
            values = [a*w + b*x + c*y + d*z for w, x, y, z in columns]
            values[4] += t
            result.append(values)
        return result

    inputs = range(n)
    outputs = range(n + 1)
    result = []
    for row in outer:
        values = None
        for j in inputs:
            scale = row[j]
            if scale:
                source = inner[j]
                if values is None:
                    values = list(source) if scale == 1 else [scale * x for x in source]
                elif scale == 1:
                    for k in outputs:
                        values[k] += source[k]
                elif scale == -1:
                    for k in outputs:
                        values[k] -= source[k]
                else:
                    for k in outputs:
                        values[k] += scale * source[k]
        if values is None:
            result.append(row)
        else:
            values[n] += row[n]
            result.append(values)
    return result


def _scalar(x, schedule, rounds):
    scale, offset = 1, 0
    for ((a, b),) in schedule:
        scale, offset = a * scale, a * offset + b
    if scale == 1:
        return (x + rounds * offset,)
    factor = scale ** rounds
    return (factor * x + offset * ((factor - 1) // (scale - 1)),)


def _extrapolate(state, levels, degree, remaining):
    # Backward differences ending at state have binomial weights
    # C(remaining + order - 1, order) at the requested later position.
    result = list(state)
    indices = range(len(state))
    weight = 1
    for order in range(1, degree + 1):
        weight = weight * (remaining + order - 1) // order
        delta = levels[order - 1]
        for j in indices:
            result[j] += weight * delta[j]
    return tuple(result)


def _routed(state, matrix, rounds):
    """Use one source index per output if the composed rows allow it."""
    fields = range(len(state))
    rules = []
    for row in matrix:
        source = scale = 0
        for j in fields:
            if row[j]:
                if scale:
                    return None
                source, scale = j, row[j]
        rules.append((source, scale, row[-1]))
    while rounds:
        if rounds & 1:
            state = [scale * state[source] + offset for source, scale, offset in rules]
        rounds >>= 1
        if rounds:
            rules = [(rules[j][0], a * rules[j][1], a * rules[j][2] + b)
                     for j, a, b in rules]
    return tuple(state)


def _power(state, schedule, rounds):
    matrix = schedule[0]
    for step in schedule[1:]:
        matrix = _compose(step, matrix)
    routed = _routed(state, matrix, rounds)
    if routed is not None:
        return routed
    while rounds:
        if rounds & 1:
            following = _run(state, (matrix,))
            if following == state:
                return state
            state = following
        rounds >>= 1
        if rounds:
            matrix = _compose(matrix, matrix)
    return state


def _periods(state, schedule, rounds):
    n = len(state)
    if n == 1:
        return _scalar(state[0], schedule, rounds)
    indices = range(n)
    starts = []
    increments = []
    levels = []
    # For F(x) = Ax + b every positive-order difference vector advances
    # under A alone. All tests below compare complete vectors at one phase.
    for t in range(n + 2):
        following = _run(state, schedule)
        if following == state or t + 1 == rounds:
            return following
        delta = [following[i] - state[i] for i in indices]
        if delta in increments:
            first = increments.index(delta)
            cycles, tail = divmod(rounds - first, t - first)
            origin = starts[first]
            partial = starts[first + tail]
            return tuple(partial[i] + cycles * (state[i] - origin[i]) for i in indices)

        starts.append(state)
        increments.append(delta)

        # A stride can have constant displacement even if individual
        # increments never repeat. Test the equally spaced samples 0, h, 2h.
        if t >= 3 and t & 1:
            stride = (t + 1) // 2
            start = starts[0]
            middle = starts[stride]
            for i in indices:
                if start[i] + following[i] != 2 * middle[i]:
                    break
            else:
                cycles, tail = divmod(rounds, stride)
                # Apply the tail's affine map to the arithmetic progression.
                base = starts[tail]
                shifted = starts[stride + tail]
                return tuple(base[i] + cycles * (shifted[i] - base[i]) for i in indices)

        for k in range(len(levels)):
            previous = levels[k]
            levels[k] = delta
            if previous == delta:
                # The next difference vanished, hence vanishes forever.
                return _extrapolate(following, levels, k + 1, rounds - t - 1)
            delta = [delta[i] - previous[i] for i in indices]
        levels.append(delta)
        state = following

    remaining = rounds - n - 2
    if remaining <= n:
        return _run(state, schedule * remaining)
    return _power(state, schedule, remaining)


def advance(state, schedule, ticks):
    """Return the state after exactly ticks individual simultaneous steps."""
    if not ticks:
        return state
    rounds, prefix = divmod(ticks, len(schedule))
    if rounds <= 4:
        return _run(state, schedule * rounds + schedule[:prefix])
    result = _periods(state, schedule, rounds)
    return _run(result, schedule[:prefix]) if prefix else result
