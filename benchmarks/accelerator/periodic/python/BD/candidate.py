"""Advance an ordered schedule of simultaneous affine updates exactly."""

from operator import add, mul, sub


def _apply(step, state):
    d = len(state)
    if d == 1:
        a, b = step[0]
        return (a * state[0] + b,)
    if d == 2:
        x, y = state
        (a, b, c), (e, f, g) = step
        return a * x + b * y + c, e * x + f * y + g
    if d == 3:
        x, y, z = state
        return tuple(a * x + b * y + c * z + e for a, b, c, e in step)
    if d == 4:
        x, y, z, w = state
        return tuple(a * x + b * y + c * z + e * w + f
                     for a, b, c, e, f in step)
    # map stops at the end of the state, before the constant field.
    return tuple(sum(map(mul, row, state), row[-1]) for row in step)


def _compose(after, before):
    """Return the affine map that applies before and then after."""
    d = len(before)
    columns = None
    result = []
    for row in after:
        bias = row[-1]
        width = d - row.count(0) + (bias == 0)
        if not width:
            result.append(row)
            continue
        if width == 1:
            for j, factor in enumerate(row):
                if factor:
                    break
            source = before[j]
            if factor == 1:
                values = source
            elif factor == -1:
                values = tuple(-v for v in source)
            else:
                values = tuple(factor * v for v in source)
        elif width == 2:
            (a, left), (b, right) = ((k, before[i]) for i, k in enumerate(row[:-1]) if k)
            if a == b == 1:
                values = tuple(map(add, left, right))
            elif a == 1 and b == -1:
                values = tuple(map(sub, left, right))
            elif a == -1 and b == 1:
                values = tuple(map(sub, right, left))
            else:
                values = tuple(a * x + b * y for x, y in zip(left, right))
        else:
            if columns is None:
                columns = tuple(zip(*before))
            values = tuple(sum(map(mul, row, col)) for col in columns)
        if bias:
            values = values[:-1] + (values[-1] + bias,)
        result.append(values)
    return tuple(result)


def _period_map(word, pool):
    """Replace repeated disjoint pairs by one shared ordered composition."""
    # A repeated pair needs at least two duplicate positions. Only use
    # this bound before substitution, when all pool entries occur.
    search = len(word) >= len(pool) + 2
    while search and len(word) >= 4:
        best = 1
        for i in range(len(word) - 3):
            pair = word[i:i + 2]
            uses = word.count(pair)
            if uses > best:
                best = uses
                chosen = pair
        if best == 1:
            break
        a, b = chosen
        word = word.replace(chosen, bytes((len(pool),)))
        pool.append(_compose(pool[b], pool[a]))
    result = pool[word[0]]
    for tag in word[1:]:
        result = _compose(pool[tag], result)
    return result


def _extrapolate(state, differences, remaining):
    # For backward differences of order k, use C(remaining + k - 1, k).
    result = list(state)
    factor = 1
    for k, delta in enumerate(differences, 1):
        factor = factor * (remaining + k - 1) // k
        for j, x in enumerate(delta):
            result[j] += factor * x
    return tuple(result)


def _jump(state, step, periods):
    """Try exact short recurrences, then square the remaining transformation."""
    d = len(state)
    if periods <= d + 1:
        for _ in range(periods):
            state = _apply(step, state)
        return state

    # Every positive-order time difference evolves under the linear part.
    # Repeated first differences certify a cycle with a possible net shift.
    history = [state]
    seen = {}
    differences = []
    for i in range(1, d + 2):
        state = _apply(step, state)
        if state == history[-1]:
            return state
        delta = tuple(map(sub, state, history[-1]))
        previous = seen.get(delta)
        if previous is not None:
            cycles, tail = divmod(periods - previous, i - previous)
            base = history[previous]
            partial = history[previous + tail]
            return tuple(x + cycles * (end - start)
                         for x, end, start in zip(partial, state, base))
        seen[delta] = i
        for level, old in enumerate(differences):
            if delta == old:
                # The next difference is zero forever, not just at this tick.
                return _extrapolate(state, differences[:level + 1], periods - i)
            differences[level] = delta
            delta = tuple(map(sub, delta, old))
        differences.append(delta)
        history.append(state)

    remaining = periods - d - 1
    while remaining:
        if remaining & 1:
            updated = _apply(step, state)
            if updated == state:
                return state
            state = updated
        remaining >>= 1
        if remaining:
            step = _compose(step, step)
    return state


def _scalar(x, schedule, ticks):
    periods, tail = divmod(ticks, len(schedule))
    a, b = 1, 0
    for (row,) in schedule:
        m, t = row
        a, b = m * a, m * b + t
    if a == 1:
        x += periods * b
    elif a == 0:
        x = b
    elif a == -1:
        if periods & 1:
            x = b - x
    else:
        power = pow(a, periods)
        x = power * x + b * ((power - 1) // (a - 1))
    for i in range(tail):
        m, t = schedule[i][0]
        x = m * x + t
    return (x,)


def advance(state, schedule, ticks):
    """Return the state after exactly ticks individual updates."""
    if ticks == 0:
        return state
    length = len(schedule)
    if ticks <= 6 or ticks < 2 * length:
        for i in range(ticks):
            state = _apply(schedule[i % length], state)
        return state
    if len(state) == 1:
        return _scalar(state[0], schedule, ticks)

    # Intern by complete tuple equality. The shortest rotation fixing this
    # word is the length of its smallest exact repeating block.
    if length == 1 or (schedule[0] == schedule[-1] and schedule.count(schedule[0]) == length):
        return _jump(state, schedule[0], ticks)
    tags = {}
    word = bytes(tags.setdefault(step, len(tags)) for step in schedule)
    length = (word + word).find(word, 1)
    periods, tail = divmod(ticks, length)

    # An unconditional reset in the last period discards all earlier work.
    for distance in range(length):
        index = (tail - 1 - distance) % length
        step = schedule[index]
        if all(not any(row[:-1]) for row in step):
            state = tuple(row[-1] for row in step)
            for j in range(1, distance + 1):
                state = _apply(schedule[(index + j) % length], state)
            return state

    combined = _period_map(word[:length], list(tags))
    state = _jump(state, combined, periods)
    for i in range(tail):
        state = _apply(schedule[i], state)
    return state
