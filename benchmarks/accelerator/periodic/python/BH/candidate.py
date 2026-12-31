"""Jump over whole schedules using exact successive state differences."""

from operator import add, mul, sub


def _run(state, steps):
    for step in steps:
        # map stops with state, leaving the last row entry as the offset.
        state = tuple(sum(map(mul, row, state), row[-1]) for row in step)
    return state


def _scalar(value, steps, count):
    scale = 1
    offset = 0
    for step in steps:
        a, b = step[0]
        scale *= a
        offset = a * offset + b
    if scale == 0:
        return offset
    if scale == 1:
        return value + count * offset
    if scale == -1:
        return offset - value if count & 1 else value
    change = (scale - 1) * value + offset
    if not change:
        return value
    return value + change * ((pow(scale, count) - 1) // (scale - 1))


def _compose(after, before):
    """Sparse linear composition in time order. Offsets cancel in differences."""
    n = len(before)
    result = []
    for row in after:
        if not row:
            result.append(())
            continue
        if len(row) == 1:
            i, factor = row[0]
            source = before[i]
            if factor == 1:
                result.append(source)
            elif factor == -1:
                result.append(tuple((j, -v) for j, v in source))
            else:
                result.append(tuple((j, factor * v) for j, v in source))
            continue
        totals = [0] * n
        for i, factor in row:
            if factor == 1:
                for j, v in before[i]:
                    totals[j] += v
            elif factor == -1:
                for j, v in before[i]:
                    totals[j] -= v
            else:
                for j, v in before[i]:
                    totals[j] += factor * v
        result.append(tuple((j, v) for j, v in enumerate(totals) if v))
    return tuple(result)


def _linear_part(schedule):
    matrix = None
    for step in schedule:
        rows = tuple(tuple((j, v) for j, v in enumerate(row[:-1]) if v)
                     for row in step)
        matrix = rows if matrix is None else _compose(rows, matrix)
    return matrix


def _apply(matrix, vector):
    out = []
    for row in matrix:
        total = 0
        for j, scale in row:
            if scale == 1:
                total += vector[j]
            elif scale == -1:
                total -= vector[j]
            else:
                total += scale * vector[j]
        out.append(total)
    return tuple(out)


def _polynomial(state, count, differences):
    # Newton's forward formula once the next difference is identically zero.
    out = list(state)
    weight = 1
    for degree, diff in enumerate(differences, 1):
        weight = weight * (count - degree + 1) // degree
        for i, x in enumerate(diff):
            if x:
                out[i] += weight * x
    return tuple(out)


def _binary(state, matrix, count, change, following):
    # One chunk advances state by change. Its next increment is following.
    while True:
        if following == change:
            return tuple(x + count * v for x, v in zip(state, change))
        if not any(following):
            return tuple(map(add, state, change))
        pair = tuple(map(add, change, following))
        if not any(pair):
            return tuple(map(add, state, change)) if count & 1 else state

        if count & 1:
            # Consume the first chunk. Shift the two-chunk increment forward
            # by one old chunk before squaring the linear part.
            state = tuple(map(add, state, change))
            pair = _apply(matrix, pair)
            if not any(pair):
                return state
        count >>= 1
        if count == 1:
            return tuple(map(add, state, pair))
        matrix = _compose(matrix, matrix)
        change = pair
        following = _apply(matrix, change)


def _periods(state, schedule, count):
    if len(state) == 1:
        return (_scalar(state[0], schedule, count),)
    first = _run(state, schedule)
    if first == state:
        return state
    second = _run(first, schedule)
    if count == 2 or second == first:
        return second
    if second == state:
        return first if count & 1 else state
    change = tuple(map(sub, first, state))
    following = tuple(map(sub, second, first))
    if following == change:
        return tuple(x + count * v for x, v in zip(state, change))
    if count <= max(4, len(state)):
        for _ in range(count - 2):
            second = _run(second, schedule)
        return second

    matrix = None
    if count >= 12:
        # D[k+1] = (matrix - I) D[k]. A vanishing difference stays zero.
        diff = tuple(map(sub, following, change))
        differences = [change]
        for degree in range(2, len(state) + 1):
            differences.append(diff)
            if degree <= 3:
                # Test low degrees before constructing any period matrix.
                # The vector limits each dot product to the linear columns.
                advanced = diff
                for step in schedule:
                    advanced = tuple(sum(map(mul, row, advanced)) for row in step)
            else:
                if matrix is None:
                    matrix = _linear_part(schedule)
                    if all(len(row) <= 1 for row in matrix):
                        break
                advanced = _apply(matrix, diff)
            if advanced == diff:
                return _polynomial(state, count, differences)
            diff = tuple(map(sub, advanced, diff))
    if matrix is None:
        matrix = _linear_part(schedule)
    return _binary(state, matrix, count, change, following)


def advance(state, schedule, ticks):
    """Return the simultaneous state after exactly ticks scheduled updates."""
    if not ticks:
        return state
    periods, tail = divmod(ticks, len(schedule))
    if periods == 1:
        state = _run(state, schedule)
    elif periods:
        state = _periods(state, schedule, periods)
    if tail:
        state = _run(state, schedule[:tail])
    return state
