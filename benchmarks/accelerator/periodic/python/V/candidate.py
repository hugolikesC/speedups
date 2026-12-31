"""Advance a repeating schedule of simultaneous integer affine updates."""

from itertools import repeat
from operator import add, mul, sub


def _run(state, steps):
    for step in steps:
        # map stops at the state length. The last coefficient is the offset.
        state = tuple(sum(map(mul, row, state), row[-1]) for row in step)
    return state


def _series(scale, count):
    """Sum powers zero through count minus one."""
    if scale == 1:
        return count
    if scale == 0:
        return 1
    if scale == -1:
        return count & 1
    return (scale ** count - 1) // (scale - 1)


def _extrapolate(state, differences, remaining):
    # The next higher backward difference vanished. Repeated summation
    # gives the coefficient binomial(remaining + order - 1, order).
    result = list(state)
    weight = 1
    for order, delta in enumerate(differences, 1):
        weight = weight * (remaining + order - 1) // order
        for i, change in enumerate(delta):
            result[i] += weight * change
    return tuple(result)


def _product(left, right):
    """Linear product. Ignore any extra offset column in the outer map."""
    n = len(right)
    zero = (0,) * n
    columns = None
    out = []
    for line in left:
        row = line[:n]
        width = n - row.count(0)
        if not width:
            value = zero
        elif width <= 2:
            value = None
            for coefficient, source in zip(row, right):
                if not coefficient:
                    continue
                if value is None:
                    value = (source if coefficient == 1
                             else tuple(map(mul, repeat(coefficient), source)))
                elif coefficient == 1:
                    value = tuple(map(add, value, source))
                elif coefficient == -1:
                    value = tuple(map(sub, value, source))
                else:
                    value = tuple(map(add, value, map(mul, repeat(coefficient), source)))
        else:
            if columns is None:
                columns = tuple(zip(*right))
            value = tuple(sum(map(mul, row, column)) for column in columns)
        out.append(value)
    return tuple(out)


def _blocks(matrix, delta):
    """Keep the dependency closure of the motion, then split disconnected blocks."""
    # An omitted row receives zero from every active displacement. It may
    # still move inside a period, so this reduction applies only to whole ones.
    active = {i for i, x in enumerate(delta) if x}
    pending = list(active)
    while pending:
        j = pending.pop()
        for i, row in enumerate(matrix):
            if row[j] and i not in active:
                active.add(i)
                pending.append(i)
    while active:
        block = [active.pop()]
        for j in block:
            neighbors = [i for i in active if matrix[j][i] or matrix[i][j]]
            active.difference_update(neighbors)
            block.extend(neighbors)
        yield sorted(block)


def _vector(matrix, delta):
    return tuple(sum(map(mul, row, delta)) for row in matrix)


def _jump(matrix, delta, count):
    """Sum count consecutive displacements starting with delta."""
    if len(delta) == 1:
        return (delta[0] * _series(matrix[0][0], count),)
    result = (0,) * len(delta)
    while count > 1:
        following = _vector(matrix, delta)
        if following == delta:
            return tuple(x + count * v for x, v in zip(result, delta))
        if not any(following):
            break
        if count & 1:
            # Consume the first block before pairing the remaining blocks.
            result = tuple(map(add, result, delta))
            delta = following
            following = _vector(matrix, delta)
        # Each pair now moves by delta + M delta. Its successor moves by
        # M squared times that distance, preserving chronological order.
        delta = tuple(map(add, delta, following))
        if not any(delta):
            return result
        count >>= 1
        if count > 1:
            matrix = _product(matrix, matrix)
    return tuple(map(add, result, delta))


def _periods(state, schedule, count):
    if count <= 2:
        for _ in range(count):
            state = _run(state, schedule)
        return state
    if len(state) == 1:
        scale, offset = 1, 0
        for step in schedule:
            a, b = step[0]
            scale, offset = a * scale, a * offset + b
        delta = (scale - 1) * state[0] + offset
        return (state[0] + _series(scale, count) * delta,)

    # Adjacent period changes follow the same linear map, without offsets.
    # So do differences of every higher order. A zero stays zero.
    history = [state]
    seen = {}
    differences = []
    for k in range(1, len(state) + 2):
        current = _run(state, schedule)
        if current == state or k == count:
            return current
        delta = tuple(map(sub, current, state))
        start = seen.get(delta)
        if start is not None:
            # A repeated change certifies a repeating sequence of changes.
            loops, tail = divmod(count - start, k - 1 - start)
            shift = map(sub, state, history[start])
            return tuple(x + loops * v for x, v in zip(history[start + tail], shift))
        seen[delta] = k - 1
        new = [delta]
        for previous in differences:
            if new[-1] == previous:
                return _extrapolate(current, new, count - k)
            new.append(tuple(map(sub, new[-1], previous)))
        differences = new
        history.append(current)
        state = current

    # Compose only the linear part. The last observed change already contains
    # the effect of every offset at the correct point in the schedule.
    matrix = tuple(row[:-1] for row in schedule[0])
    for step in schedule[1:]:
        matrix = _product(step, matrix)
    # Reuse the known displacement from period k - 1 to period k.
    result = list(history[-2])
    for block in _blocks(matrix, delta):
        if len(block) == len(state):
            part, change = matrix, delta
        else:
            part = tuple(tuple(matrix[i][j] for j in block) for i in block)
            change = tuple(delta[i] for i in block)
        for i, distance in zip(block, _jump(part, change, count - k + 1)):
            result[i] += distance
    return tuple(result)


def advance(state, schedule, ticks):
    if not ticks:
        return state
    periods, tail = divmod(ticks, len(schedule))
    if periods:
        state = _periods(state, schedule, periods)
    return _run(state, schedule[:tail]) if tail else state
