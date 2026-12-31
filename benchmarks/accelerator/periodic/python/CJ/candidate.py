"""Exact jumps through repeated affine schedules with sparse differences."""

from itertools import repeat
from math import comb
from operator import add, itemgetter, mul, neg, sub


def _apply(state, step):
    # map stops with state, leaving the final entry of each row as the bias.
    return tuple(sum(map(mul, row, state), row[-1]) for row in step)


def _linear(v, schedule):
    """Apply just the linear part of a period to a difference vector."""
    d = len(v)
    for step in schedule:
        if d >= 4:
            zeros = v.count(0)
            if zeros == d:
                return v
            if zeros == d - 1:
                j = 0
                while not v[j]:
                    j += 1
                x = v[j]
                column = map(itemgetter(j), step)
                v = tuple(column) if x == 1 else tuple(map(mul, repeat(x), column))
                continue
            if zeros == d - 2:
                i, j = (k for k, x in enumerate(v) if x)
                x, y = v[i], v[j]
                v = tuple(row[i] * x + row[j] * y for row in step)
                continue
        v = tuple(sum(map(mul, row, v)) for row in step)
    return v


def _differences(state, first, schedule, periods):
    """Reduce the remaining sum by either a shift or a forward difference."""
    d = len(state)
    v = tuple(map(sub, first, state))
    r, k = periods, 0
    terms = []
    # With L the linear period map the outstanding sum is
    # sum(comb(r-1-j, k) * L**j * v for j in range(r-k)).
    for _ in range(2 * d):
        if r == k + 1:
            terms.append((v, 1, 0))
            break
        w = _linear(v, schedule)
        if w == v:
            terms.append((v, r, k + 1))
            break
        zeros = w.count(0)
        if zeros == d:
            terms.append((v, r - 1, k))
            break
        diff = tuple(map(sub, w, v))
        # Both recurrences are exact. Prefer the sparser residual, with
        # at most d applications of each operator before falling back.
        if k < d and (periods - r == d or diff.count(0) >= zeros):
            k += 1
            next_v = diff
        else:
            r -= 1
            next_v = w
        terms.append((v, r, k))
        v = next_v
    else:
        return None

    # Delay large coefficient arithmetic until the reduction has succeeded.
    result = list(state)
    for vector, upper, lower in terms:
        weight = comb(upper, lower)
        for i, value in enumerate(vector):
            if value:
                result[i] += weight * value
    return tuple(result)


def _compose(after, before):
    """Compose in time order, skipping zeros and sharing unchanged rows."""
    rows = []
    for row in after:
        total = None
        for c, source in zip(row, before):
            if not c:
                continue
            if total is None:
                if c == 1:
                    total = source
                elif c == -1:
                    total = tuple(map(neg, source))
                else:
                    total = tuple(map(mul, repeat(c), source))
            elif c == 1:
                total = tuple(map(add, total, source))
            elif c == -1:
                total = tuple(map(sub, total, source))
            else:
                total = tuple(map(add, total, map(mul, repeat(c), source)))
        if total is None:
            total = row
        elif row[-1]:
            total = total[:-1] + (total[-1] + row[-1],)
        rows.append(total)
    return tuple(rows)


def _copy_jump(state, schedule, n):
    """Combine signed copies and resets without building a dense period."""
    d = len(state)
    links = None
    for step in schedule:
        current = []
        for row in step:
            zeros = row.count(0) - (row[-1] == 0)
            if zeros == d:
                current.append((-1, 0, row[-1]))
                continue
            if zeros != d - 1:
                return None
            j = 0
            while not row[j]:
                j += 1
            c = row[j]
            if c not in (-1, 1):
                return None
            if links is None:
                current.append((j, c, row[-1]))
            else:
                source, sign, offset = links[j]
                current.append((source, c * sign, row[-1] + c * offset))
        links = current

    # Each path ends at a constant or visits a previously seen coordinate.
    answer = []
    for node in range(d):
        seen = {}
        path = []
        sign, offset = 1, 0
        while node not in seen and len(path) < n:
            seen[node] = len(path)
            path.append((node, sign, offset))
            node, c, bias = links[node]
            offset += sign * bias
            sign *= c
            if not sign:
                break
        if not sign:
            answer.append(offset)
        elif len(path) == n:
            answer.append(offset + sign * state[node])
        else:
            start = seen[node]
            turns, tail = divmod(n - start, len(path) - start)
            _, initial_sign, initial_bias = path[start]
            source, final_sign, final_bias = path[start + tail]
            partial = final_bias + final_sign * state[source]
            if initial_sign == sign:
                answer.append(partial + turns * (offset - initial_bias))
            elif turns & 1:
                # A negative cycle is a reflection, whose square is identity.
                answer.append(offset + initial_bias - partial)
            else:
                answer.append(partial)
    return tuple(answer)


def _power(state, schedule, n):
    step = schedule[0]
    for later in schedule[1:]:
        step = _compose(later, step)
    if len(schedule) > 1:
        simple = _copy_jump(state, (step,), n)
        if simple is not None:
            return simple
    # Alternating growth can disappear when two periods are combined.
    # Try this once only when another bounded reduction can skip work.
    if n > 4 * len(state) + 1:
        if n & 1:
            state = _apply(state, step)
        n >>= 1
        step = _compose(step, step)
        first = _apply(state, step)
        if first == state:
            return state
        result = _differences(state, first, (step,), n)
        if result is not None:
            return result
        state, n = first, n - 1

    while n:
        if n & 1:
            state = _apply(state, step)
        n >>= 1
        if n:
            square = _compose(step, step)
            if square == step:
                return _apply(state, step)
            step = square
    return state


def advance(state, schedule, ticks):
    """Run exactly ticks simultaneous updates, returning the final state."""
    if not ticks:
        return state
    periods, tail = divmod(ticks, len(schedule))
    if periods <= 2:
        for _ in range(periods):
            for step in schedule:
                state = _apply(state, step)
    else:
        result = _copy_jump(state, schedule, periods) if periods > len(state) else None
        if result is not None:
            state = result
        else:
            first = state
            for step in schedule:
                first = _apply(first, step)
            if first != state:
                result = _differences(state, first, schedule, periods)
                state = _power(first, schedule, periods - 1) if result is None else result
    for step in schedule[:tail]:
        state = _apply(state, step)
    return state
