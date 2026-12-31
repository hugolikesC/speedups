"""Advance a finite schedule of simultaneous integer affine updates."""

from operator import add, mul, sub


def _apply(step, state):
    # map stops at the end of state. The final column is the constant.
    return tuple(sum(map(mul, row, state), row[-1]) for row in step)


def _compose(after, before):
    """Apply before and then after, keeping the constant in the last column."""
    d = len(after)
    columns = None
    rows = []
    for row in after:
        bias = row[-1]
        arity = d + (bias == 0) - row.count(0)
        if not arity:
            rows.append(row)
            continue
        if arity <= 2:
            sparse = [(v, before[j]) for j, v in enumerate(row[:-1]) if v]
            a, x = sparse[0]
            if arity == 1:
                if a == 1:
                    rows.append(x if not bias else x[:-1] + (x[-1] + bias,))
                    continue
                result = [a * v for v in x]
            else:
                b, y = sparse[1]
                if a == b == 1:
                    result = list(map(add, x, y))
                elif a == 1 and b == -1:
                    result = list(map(sub, x, y))
                else:
                    result = [a * v + b * w for v, w in zip(x, y)]
        else:
            if columns is None:
                columns = tuple(zip(*before))
            result = [sum(map(mul, row, col)) for col in columns]
        result[-1] += bias
        rows.append(tuple(result))
    return tuple(rows)


def _repeat(x, a, b, n):
    """Apply the scalar map a*x+b a positive number of times."""
    if a == 1:
        return x + n * b
    if a == 0:
        return b
    if a == -1:
        return b - x if n & 1 else x
    if a * x + b == x:
        return x
    power = pow(a, n)
    return power * x + b * ((power - 1) // (a - 1))


def _links(step):
    """Represent a reset or a single scaled dependency by one triple."""
    d = len(step)
    links = []
    for i, row in enumerate(step):
        count = d + (row[-1] == 0) - row.count(0)
        if count > 1:
            return None
        if not count or row[i]:
            links.append((i, row[i], row[-1]))
        else:
            for j, a in enumerate(row):
                if a:
                    links.append((j, a, row[-1]))
                    break
    return links


def _permutation(state, links, n):
    """Walk each permutation cycle once and slide the remaining offset sum."""
    out = [None] * len(state)
    for start, (dest, _, bias) in enumerate(links):
        if dest == start:
            out[start] = state[start] + n * bias
        elif out[start] is None:
            cycle = [start]
            prefix = [0, bias]
            while dest != start:
                cycle.append(dest)
                dest, _, bias = links[dest]
                prefix.append(prefix[-1] + bias)
            length = len(cycle)
            laps, shift = divmod(n, length)
            drift = laps * prefix[-1]
            for k, node in enumerate(cycle):
                j = k + shift
                if j < length:
                    delta = prefix[j] - prefix[k]
                else:
                    j -= length
                    delta = prefix[-1] - prefix[k] + prefix[j]
                out[node] = state[cycle[j]] + drift + delta
    return tuple(out)


def _follow(state, links, start, n):
    """Trace one dependency until its reset, endpoint or first repeated node."""
    dest, a, b = links[start]
    if not a or dest == start:
        return _repeat(state[start], a, b, n)

    path = []
    seen = {}
    node, scale, shift = start, 1, 0
    while node not in seen:
        if len(path) == n:
            return scale * state[node] + shift
        seen[node] = len(path)
        path.append((node, scale, shift))
        node, a, b = links[node]
        shift += scale * b
        if not a:
            return shift
        scale *= a

    first = seen[node]
    laps, remainder = divmod(n - first, len(path) - first)
    _, prefix_scale, prefix_shift = path[first]
    # The prefix is P(x) = prefix_scale*x + prefix_shift. The extra
    # lap C gives P(C(x)) = gain*P(x) + shift - gain*prefix_shift.
    gain = scale // prefix_scale
    last, u, v = path[first + remainder]
    return _repeat(u * state[last] + v, gain, shift - gain * prefix_shift, laps)


def _simple(state, links, n):
    if len({j for j, a, _ in links if a == 1}) == len(state):
        return _permutation(state, links, n)
    return tuple(_follow(state, links, i, n) for i in range(len(state)))


def _extend(state, differences, n):
    """Newton's backward formula for an exact polynomial continuation."""
    out = list(state)
    choose = 1
    for k, vector in enumerate(differences, 1):
        choose = choose * (n + k - 1) // k
        for i, x in enumerate(vector):
            out[i] += choose * x
    return tuple(out)


def _power(state, step, n):
    links = _links(step)
    if links is not None:
        return _simple(state, links, n)

    # For x' = A*x+b, consecutive increments and every higher difference
    # evolve by multiplication by A. Repetition or zero therefore persists.
    history = [state]
    seen = {}
    differences = []
    for t in range(len(state) + 1):
        new = _apply(step, state)
        if new == state or t + 1 == n:
            return new
        delta = tuple(map(sub, new, state))
        earlier = seen.get(delta)
        if earlier is not None:
            laps, extra = divmod(n - earlier, t - earlier)
            return tuple(x + laps * (y - z) for x, y, z in zip(
                history[earlier + extra], state, history[earlier]))
        seen[delta] = t
        for k, old in enumerate(differences):
            differences[k] = delta
            if delta == old:
                return _extend(new, differences[:k + 1], n - t - 1)
            delta = tuple(map(sub, delta, old))
        differences.append(delta)
        history.append(new)
        state = new

    # Only the unconsumed periods remain. A square can expose simpler rows.
    n -= len(history) - 1
    while n:
        if n & 1:
            new = _apply(step, state)
            if new == state:
                return state
            state = new
        n >>= 1
        if n:
            step = _compose(step, step)
            if n > 2:
                links = _links(step)
                if links is not None:
                    return _simple(state, links, n)
    return state


def advance(state, schedule, ticks):
    """Return the state immediately after exactly ticks individual steps."""
    if not ticks:
        return state
    if ticks == 1:
        return _apply(schedule[0], state)
    periods, tail = divmod(ticks, len(schedule))
    if len(state) == 1:
        x = state[0]
        if periods:
            a, b = 1, 0
            for ((u, v),) in schedule:
                a, b = u * a, u * b + v
            x = _repeat(x, a, b, periods)
        for j in range(tail):
            u, v = schedule[j][0]
            x = u * x + v
        return (x,)

    if periods <= 2 or ticks <= 6:
        for _ in range(periods):
            for step in schedule:
                state = _apply(step, state)
    else:
        # Negative indices continue backward into the final complete period.
        # A whole-state reset makes everything before it irrelevant.
        if len(schedule) > 1:
            d = len(state)
            for i in range(tail - 1, tail - len(schedule) - 1, -1):
                step = schedule[i]
                if all(row.count(0) == d + (row[-1] == 0) for row in step):
                    state = tuple(row[-1] for row in step)
                    for j in range(i + 1, tail):
                        state = _apply(schedule[j], state)
                    return state
        period = schedule[0]
        for j in range(1, len(schedule)):
            period = _compose(schedule[j], period)
        state = _power(state, period, periods)
    for j in range(tail):
        state = _apply(schedule[j], state)
    return state
