"""Advance a bounded, repeating schedule of simultaneous affine updates.

All input coefficients and the initial state are plain integers. The solver
uses exact recurrences or powers of a complete period. It has no warm-up
phase, shared plan cache or compiled dependency.
"""

__all__ = ("advance",)

_BITS = 4096


def _guard(values):
    if any(x.bit_length() > _BITS for x in values):
        raise OverflowError("repeated update exceeded the 4096-bit budget")


def _validate(state, schedule, ticks):
    if type(ticks) is not int or not 0 <= ticks <= 10**15:
        raise ValueError("ticks must be a plain integer from 0 to 10**15")
    if type(state) is not tuple or not 1 <= len(state) <= 16:
        raise ValueError("expected a tuple of 1 to 16 state fields")
    d = len(state)
    if type(schedule) is not tuple or not 1 <= len(schedule) <= 16:
        raise ValueError("expected 1 to 16 steps in a tuple")

    def check(row, size):
        if type(row) is not tuple or len(row) != size:
            raise ValueError(f"expected a tuple of {size} fields")
        for x in row:
            if type(x) is not int or not -1000000 <= x <= 1000000:
                raise ValueError("fields must be plain integers in [-1000000, 1000000]")

    check(state, d)
    for step in schedule:
        if type(step) is not tuple or len(step) != d:
            raise ValueError("one update row required per state field")
        for row in step:
            check(row, d + 1)


def advance(state, schedule, ticks):
    """Return the final integer tuple after a given number of individual steps.

    All rows of a step read the old state. Each row holds one coefficient
    per field, followed by a constant. The schedule repeats from its first
    step. This interface is for bounded growth and raises OverflowError on
    oversized powers or results. See docs/periodic.md for the exact domain.
    """
    _validate(state, schedule, ticks)
    result = _advance(state, schedule, ticks)
    _guard(result)
    return result


def _reference(state, schedule, ticks):
    """Use a constant coordinate and dense matrix powers as an independent check."""
    _validate(state, schedule, ticks)
    d = len(state)
    constant = (0,) * d + (1,)

    def multiply(a, b):
        cols = tuple(zip(*b))
        result = tuple(tuple(sum(u*v for u, v in zip(row, col)) for col in cols) for row in a)
        for row in result:
            _guard(row)
        return result

    periods, tail = divmod(ticks, len(schedule))
    out = tuple((x,) for x in state + (1,))
    if periods:
        operator = tuple(tuple(int(i == j) for j in range(d+1)) for i in range(d+1))
        for step in schedule:
            operator = multiply(step + (constant,), operator)
        while periods:
            if periods & 1:
                out = multiply(operator, out)
            periods >>= 1
            if periods:
                operator = multiply(operator, operator)
    for step in schedule[:tail]:
        out = multiply(step + (constant,), out)
    return tuple(r[0] for r in out[:-1])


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
    # Establish a lower bound on the result size before allocating a power.
    if abs(scale) >= 2 and rounds * (scale.bit_length() - 1) >= _BITS:
        raise OverflowError("repeated update exceeded the 4096-bit budget")
    factor = scale ** rounds
    _guard((factor,))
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
            _guard(state)
        rounds >>= 1
        if rounds:
            rules = [(rules[j][0], a * rules[j][1], a * rules[j][2] + b)
                     for j, a, b in rules]
            _guard(x for _, scale, offset in rules for x in (scale, offset))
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
            _guard(following)
            if following == state:
                return state
            state = following
        rounds >>= 1
        if rounds:
            matrix = _compose(matrix, matrix)
            _guard(x for row in matrix for x in row)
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
        _guard(following)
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


def _advance(state, schedule, ticks):
    """Return the state after exactly ticks individual simultaneous steps."""
    if not ticks:
        return state
    rounds, prefix = divmod(ticks, len(schedule))
    if rounds <= 4:
        return _run(state, schedule * rounds + schedule[:prefix])
    result = _periods(state, schedule, rounds)
    return _run(result, schedule[:prefix]) if prefix else result
