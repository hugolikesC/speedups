"""Jump through a repeating schedule of simultaneous integer updates."""

from itertools import repeat
from math import comb
from operator import add, mul, neg, sub


def _apply(state, step):
    if len(state) == 2:
        x, y = state
        return tuple(a*x + b*y + c for a, b, c in step)
    if len(state) == 3:
        x, y, z = state
        return tuple(a*x + b*y + c*z + k for a, b, c, k in step)
    # map stops at the shorter argument, leaving the final offset separate.
    return tuple(sum(map(mul, row, state), row[-1]) for row in step)


def _compose(after, before):
    """Substitute the rows of before into after, in that order."""
    n = len(before)
    output = []
    for i, row in enumerate(after):
        bias = row[-1]
        zeros = row.count(0) + bool(bias)  # Count the offset as zero.
        if zeros == n + 1:
            output.append(row)
            continue
        if zeros == n and row[i] == 1:
            result = before[i]
        else:
            result = None
            for j, c in enumerate(row[:-1]):
                if not c:
                    continue
                source = before[j]
                if result is None:
                    if c == 1:
                        result = source
                    elif c == -1:
                        result = tuple(map(neg, source))
                    else:
                        result = tuple(map(mul, source, repeat(c)))
                elif c == 1:
                    result = tuple(map(add, result, source))
                elif c == -1:
                    result = tuple(map(sub, result, source))
                else:
                    result = tuple(map(add, result, map(mul, source, repeat(c))))
        if bias:
            result = result[:-1] + (result[-1] + bias,)
        output.append(result)
    return tuple(output)


def _scalar(x, a, b, count):
    """Apply x -> a*x + b a positive number of times."""
    if a == 1:
        return x + count * b
    if not a:
        return b
    if a == -1:
        return b - x if count & 1 else x
    if a * x + b == x:
        return x
    scale = pow(a, count)
    return scale * x + ((scale - 1) // (a - 1)) * b


def _routes(state, matrix, count):
    """Each output has at most one input. Follow its indices backwards."""
    links = []
    for i, row in enumerate(matrix):
        # A constant is a self-loop with multiplier zero.
        j = i if row[i] else next((k for k, a in enumerate(row[:-1]) if a), i)
        links.append((j, row[j], row[-1]))
    result = []
    for i, (j, a, b) in enumerate(links):
        if i == j:
            result.append(_scalar(state[i], a, b, count))
            continue
        path = []
        first = {}
        node = i
        while node not in first and len(path) < count:
            first[node] = len(path)
            path.append(node)
            node = links[node][0]
        if len(path) == count:
            value = state[node]
        else:
            start = first[node]
            periods, tail = divmod(count - start, len(path) - start)
            # The partial cycle acts first, then complete cycles, then
            # the acyclic prefix. A composition need not commute.
            value = state[path[start + tail]]
            for k in reversed(path[start:start + tail]):
                _, scale, offset = links[k]
                value = scale * value + offset
            a, b = 1, 0
            for k in reversed(path[start:]):
                _, scale, offset = links[k]
                a, b = scale * a, scale * b + offset
            value = _scalar(value, a, b, periods)
            del path[start:]
        for k in reversed(path):
            _, scale, offset = links[k]
            value = scale * value + offset
        result.append(value)
    return tuple(result)


def _drift(levels, start, span, order, target):
    """Sum the polynomial displacement x[i+span] - x[i] along one residue."""
    elapsed = target - start
    if span == 1:
        # Ordinary Newton forward differences, including linear drift.
        result = list(levels[0][start])
        for h in range(1, order + 1):
            weight = comb(elapsed, h)
            for i, v in enumerate(levels[h][start]):
                result[i] += weight * v
        return tuple(result)

    # For r = elapsed % span, weight[h] sums C(r+j*span, h) over the
    # whole spans. Telescope successive C(r+j*span, h+1) and expand each
    # by Vandermonde's identity to solve for one new weight at a time.
    r = elapsed % span
    result = list(levels[0][start + r])
    weights = []
    for h in range(order):
        numerator = comb(elapsed, h + 1) - comb(r, h + 1)
        for j, w in enumerate(weights):
            numerator -= comb(span, h + 1 - j) * w
        weight = numerator // span
        weights.append(weight)
        row = levels[h]
        for i, (u, v) in enumerate(zip(row[start], row[start + span])):
            result[i] += weight * (v - u)
    return tuple(result)


def _probe(state, matrix, count):
    """Try at most d+1 periods, retaining the progress on a miss."""
    history = [state]
    levels = [history]
    limit = min(len(state) + 1, count)
    for t in range(1, limit + 1):
        nxt = _apply(state, matrix)
        if t == count or nxt == state:
            return nxt, 0
        if nxt in history:
            start = history.index(nxt)
            return history[start + (count - start) % (t - start)], 0
        delta = tuple(map(sub, nxt, state))
        history.append(nxt)
        # levels[k][i] is the kth forward difference at index i. For k>0
        # it evolves by the linear part alone, so equality persists.
        for k in range(1, t):
            row = levels[k]
            if delta == row[-1]:
                return _drift(levels, len(row) - 1, 1, k, count), 0
            # A longer repetition also persists until the final probe.
            if (k == 1 or t == limit) and delta in row:
                start = row.index(delta)
                return _drift(levels, start, len(row) - start, k, count), 0
            higher = tuple(map(sub, delta, row[-1]))
            row.append(delta)
            delta = higher
        levels.append([delta])
        state = nxt
    return state, count - limit


def _jump(state, matrix, count):
    n = len(state)
    first = True
    while count > 3:
        if all(row.count(0) + bool(row[-1]) >= n for row in matrix):
            return _routes(state, matrix, count)
        if first:
            state, count = _probe(state, matrix, count)
            first = False
            if count <= 3:
                break
        if count & 1:
            state = _apply(state, matrix)
        count //= 2
        matrix = _compose(matrix, matrix)
    for _ in range(count):
        state = _apply(state, matrix)
    return state


def advance(state, schedule, ticks):
    """Return the simultaneous state after exactly ticks individual steps."""
    if not ticks:
        return state
    periods, tail = divmod(ticks, len(schedule))
    if len(state) == 1:
        x = state[0]
        if periods:
            a, b = schedule[0][0]
            for step in schedule[1:]:
                k, c = step[0]
                a, b = k * a, k * b + c
            x = _scalar(x, a, b, periods)
        for step in schedule[:tail]:
            k, c = step[0]
            x = k * x + c
        return (x,)
    if periods >= 3:
        # Keep the prefix as we compose it. The partial period acts on the
        # final state, after all complete periods, even for a noncommuting pair.
        matrix = prefix = None
        for end, step in enumerate(schedule, 1):
            matrix = step if matrix is None else _compose(step, matrix)
            if not any(matrix[0][:-1]) and all(not any(row[:-1]) for row in matrix[1:]):
                # This phase erases the entire input. Start at its most
                # recent occurrence, which can lie in the preceding period.
                state = tuple(row[-1] for row in matrix)
                suffix = schedule[end:tail] if end <= tail else schedule[end:] + schedule[:tail]
                for rest in suffix:
                    state = _apply(state, rest)
                return state
            if end == tail:
                prefix = matrix
        state = _jump(state, matrix, periods)
        return _apply(state, prefix) if prefix is not None else state
    for _ in range(periods):
        for step in schedule:
            state = _apply(state, step)
    for step in schedule[:tail]:
        state = _apply(state, step)
    return state
