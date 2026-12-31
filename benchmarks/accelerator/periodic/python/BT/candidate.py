"""Exact jumps for cyclic lists of simultaneous integer affine updates."""

from operator import mul, sub


# A reset is a bare integer. One dependency uses (source, scale, offset).
# Only mixed rows carry a tuple of (source, scale) pairs and an offset.
def _pack(coefficients, offset):
    terms = tuple((i, a) for i, a in enumerate(coefficients) if a)
    if not terms:
        return offset
    if len(terms) == 1:
        return (*terms[0], offset)
    return terms, offset


def _read(row):
    offset = row[-1]
    nonzero = len(row) - 1 + (offset == 0) - row.count(0)
    if nonzero == 0:
        return offset
    if nonzero == 1 and 1 in row:
        j = row.index(1)
        if j < len(row) - 1:
            return j, 1, offset
    return _pack(row[:-1], offset)


def _compose(outer, inner, raw=None):
    """Compose outer after inner. Only read raw rows still in use."""
    out = []
    for row in outer:
        if type(row) is int:
            out.append(row)
            continue
        if len(row) == 3:
            j, a, b = row
            source = inner[j]
            if source is None:
                source = inner[j] = _read(raw[j])
            if a == 1 and b == 0:
                out.append(source)
            elif type(source) is int:
                out.append(a * source + b)
            elif len(source) == 3:
                out.append((source[0], a * source[1], a * source[2] + b))
            else:
                pairs, c = source
                if a != 1:
                    pairs = tuple((k, a * m) for k, m in pairs)
                out.append((pairs, a * c + b))
            continue

        terms, offset = row
        coefficients = [0] * len(inner)
        for j, a in terms:
            source = inner[j]
            if source is None:
                source = inner[j] = _read(raw[j])
            if type(source) is int:
                offset += a * source
            elif len(source) == 3:
                coefficients[source[0]] += a * source[1]
                offset += a * source[2]
            else:
                offset += a * source[1]
                for k, m in source[0]:
                    coefficients[k] += a * m
        out.append(_pack(coefficients, offset))
    return tuple(out)


def _apply(transform, state):
    result = []
    for row in transform:
        if type(row) is int:
            result.append(row)
        elif len(row) == 3:
            result.append(row[1] * state[row[0]] + row[2])
        else:
            terms, total = row
            for j, a in terms:
                total += a * state[j]
            result.append(total)
    return tuple(result)


def _repeat(value, scale, offset, n):
    """Repeat value -> scale * value + offset exactly n times."""
    if scale == 1:
        return value + n * offset
    if scale == -1:
        return offset - value if n & 1 else value
    if scale == 0:
        return offset
    power = pow(scale, n)
    return power * value + offset * ((power - 1) // (scale - 1))


def _follow(transform, state, n):
    """Each output traces one path to a reset, a cycle or the time boundary."""
    result = []
    for root, row in enumerate(transform):
        if type(row) is int:
            result.append(row)
            continue
        if row[0] == root:
            result.append(_repeat(state[root], row[1], row[2], n))
            continue
        j = root
        path = []
        seen = [-1] * len(state)
        while len(path) < n and seen[j] < 0:
            current = transform[j]
            if type(current) is int:
                value = current
                break
            seen[j] = len(path)
            path.append(current)
            j = current[0]
        else:
            value = state[j]
            if len(path) < n:
                start = seen[j]
                cycle = path[start:]
                turns, tail = divmod(n - start, len(cycle))
                # The outermost substitution is the first link we saw.
                if tail:
                    value = state[cycle[tail - 1][0]]
                    for _, a, b in reversed(cycle[:tail]):
                        value = a * value + b
                scale, offset = 1, 0
                for _, a, b in reversed(cycle):
                    scale *= a
                    offset = a * offset + b
                value = _repeat(value, scale, offset, turns)
                del path[start:]
        for _, a, b in reversed(path):
            value = a * value + b
        result.append(value)
    return tuple(result)


def _extend(diagonal, degree, remaining):
    # Backward differences at the latest point. The multiplier of order k
    # is the binomial coefficient (remaining + k - 1 choose k).
    result = list(diagonal[0])
    factor = 1
    for k in range(1, degree + 1):
        factor = factor * (remaining + k - 1) // k
        for i, delta in enumerate(diagonal[k]):
            result[i] += factor * delta
    return tuple(result)


def _jump(transform, state, n):
    if all(type(row) is int or len(row) == 3 for row in transform):
        return _follow(transform, state, n)

    # A positive-order difference of an affine orbit evolves by its
    # linear part alone. A zero difference vector stays zero forever.
    if n <= 4:
        for _ in range(n):
            state = _apply(transform, state)
        return state
    diagonal = [state]
    first_delta = None
    for span in range(len(state) + 2):
        value = _apply(transform, diagonal[0])
        n -= 1
        if not n:
            return value
        for k, previous in enumerate(diagonal):
            diagonal[k] = value
            if value == previous:
                return _extend(diagonal, k, n)
            value = tuple(map(sub, value, previous))
        diagonal.append(value)
        if span == 0:
            first_delta = diagonal[1]
            first_state = diagonal[0]
        elif diagonal[1] == first_delta:
            # A repeated increment means subsequent increments repeat too.
            # Skip their net drift, including when the state never repeats.
            turns, tail = divmod(n, span)
            partial = diagonal[0]
            for _ in range(tail):
                partial = _apply(transform, partial)
            return tuple(x + turns * (end - start)
                         for x, end, start in zip(partial, diagonal[0], first_state))

    # The bounded probe already advanced the state. Power only the rest.
    state = diagonal[0]
    while n > 3:
        if n & 1:
            state = _apply(transform, state)
        n >>= 1
        transform = _compose(transform, transform)
        if all(type(row) is int or len(row) == 3 for row in transform):
            return _follow(transform, state, n)
    for _ in range(n):
        state = _apply(transform, state)
    return state


def advance(state, schedule, ticks):
    if not ticks:
        return state
    periods, tail = divmod(ticks, len(schedule))
    if len(state) == 1:
        value = state[0]
        if periods:
            scale, offset = 1, 0
            for ((a, b),) in schedule:
                scale *= a
                offset = a * offset + b
            value = _repeat(value, scale, offset, periods)
        for i in range(tail):
            a, b = schedule[i][0]
            value = a * value + b
        return (value,)

    if periods <= 2:
        for _ in range(periods):
            for step in schedule:
                state = tuple(sum(map(mul, row, state), row[-1]) for row in step)
    else:
        # Substitute from the last step back. Overwritten fields can die
        # before the steps that produced them need to be inspected.
        period = tuple(map(_read, schedule[-1]))
        for i in range(len(schedule) - 2, -1, -1):
            if all(type(row) is int for row in period):
                break
            period = _compose(period, [None] * len(state), schedule[i])
        state = _jump(period, state, periods)
    for i in range(tail):
        state = tuple(sum(map(mul, row, state), row[-1]) for row in schedule[i])
    return state
