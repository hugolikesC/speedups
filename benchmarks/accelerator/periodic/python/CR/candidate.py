"""First-call exact jumps for short schedules of simultaneous affine updates."""


def _literal(state, steps):
    # map stops at the end of the shorter state, before the affine offset.
    multiply = int.__mul__
    for step in steps:
        state = tuple(sum(map(multiply, state, row), row[-1]) for row in step)
    return state


def _dot(left, right):
    """Integer fallback on Python versions without math.sumprod."""
    return sum(map(int.__mul__, left, right))


def _choose_dot():
    try:
        from math import sumprod
    except ImportError:
        return _dot
    return sumprod


def _compose(after, before, dot):
    """Form after(before(x)). Choose a product for each current output row."""
    d = len(after)
    columns = sparse = None
    result = []
    for row in after:
        bias = row[-1]
        active = d - row.count(0) + (bias == 0)
        if not active:
            result.append(row)
            continue
        if active == 1:
            for j, scale in enumerate(row):
                if scale:
                    break
            source = before[j]
            if scale == 1 and not bias:
                result.append(source)
                continue
            out = list(source) if scale == 1 else [scale * v for v in source]
            out[-1] += bias
            result.append(tuple(out))
        elif active * 2 <= d:
            # Index only the input rows reached by sparse products.
            if sparse is None:
                sparse = [None] * d
            out = [0] * d + [bias]
            for j, scale in enumerate(row[:-1]):
                if not scale:
                    continue
                pairs = sparse[j]
                if pairs is None:
                    pairs = sparse[j] = [(k, x) for k, x in enumerate(before[j]) if x]
                if scale == 1:
                    for k, x in pairs:
                        out[k] += x
                else:
                    for k, x in pairs:
                        out[k] += scale * x
            result.append(tuple(out))
        else:
            # The last augmented row propagates the outer offset exactly once.
            if columns is None:
                columns = tuple(zip(*before, (0,) * d + (1,)))
            result.append(tuple(dot(row, column) for column in columns))
    return tuple(result)


def _one_source(matrix):
    # Ignore the affine offset when counting empty input positions.
    minimum_zeros = len(matrix) - 1
    return all(row.count(0) - (row[-1] == 0) >= minimum_zeros for row in matrix)


def _links(state, matrix, count):
    """Binary lifting for rows reading at most one field, including resets."""
    links = []
    for row in matrix:
        for i, a in enumerate(row[:-1]):
            if a:
                links.append((i, a, row[-1]))
                break
        else:
            links.append((0, 0, row[-1]))
    while count:
        if count & 1:
            state = tuple(a * state[j] + b for j, a, b in links)
        count >>= 1
        if count:
            doubled = []
            for j, a, b in links:
                k, c, e = links[j]
                doubled.append((k, a * c, a * e + b))
            links = doubled
    return state


def _differences(state, matrix, count, dot):
    """Accept a polynomial trajectory only after a zero forward difference."""
    d = len(state)
    point = state + (1,)
    delta = tuple(dot(row, point) - x for row, x in zip(matrix, state))
    differences = []
    for _ in range(d):
        differences.append(delta)
        vector = delta + (0,)
        image = tuple(dot(row, vector) for row in matrix)
        if image == delta:
            answer = list(state)
            choose = 1
            for k, change in enumerate(differences, 1):
                choose = choose * (count - k + 1) // k
                for i, value in enumerate(change):
                    answer[i] += choose * value
            return tuple(answer)
        delta = tuple(map(int.__sub__, image, delta))
    return None


def _jump(state, schedule, count):
    # A few actual periods can settle a pipeline or expose simple growth.
    seen = [state]
    increments = []
    curvature = None
    for i in range(1, 5):
        current = _literal(state, schedule)
        if current in seen:
            first = seen.index(current)
            return seen[first + (count - first) % (i - first)]
        delta = tuple(map(int.__sub__, current, state))
        if delta in increments:
            # An exact repeat of a change proves a cycle of changes, even
            # when accumulated totals keep the states themselves distinct.
            first = increments.index(delta)
            rounds, tail = divmod(count - first, i - 1 - first)
            return tuple(
                partial + rounds * (end - start)
                for partial, end, start in zip(seen[first + tail], state, seen[first])
            )
        if increments:
            second = tuple(map(int.__sub__, delta, increments[-1]))
            if second == curvature:
                left = count - i
                scale = left * (left + 1) // 2
                return tuple(
                    x + left * v + scale * a
                    for x, v, a in zip(current, delta, second)
                )
            curvature = second
        seen.append(current)
        increments.append(delta)
        state = current

    count -= 4
    d = len(state)
    if count <= d:
        for _ in range(count):
            state = _literal(state, schedule)
        return state

    matrix = schedule[0]
    dot = None
    if len(schedule) > 1:
        dot = _choose_dot()
        for step in schedule[1:]:
            matrix = _compose(step, matrix, dot)

    tried = False
    while count > d:
        if _one_source(matrix):
            return _links(state, matrix, count)
        if dot is None:
            dot = _choose_dot()
        # Trace selects a candidate only. The difference test is the proof.
        if not tried and count > 2 * d and sum(r[i] for i, r in enumerate(matrix)) == d:
            tried = True
            answer = _differences(state, matrix, count, dot)
            if answer is not None:
                return answer
        if count & 1:
            point = state + (1,)
            state = tuple(dot(row, point) for row in matrix)
        count >>= 1
        matrix = _compose(matrix, matrix, dot)

    # The remaining few matrix-vector applications cost at most d steps.
    for _ in range(count):
        point = state + (1,)
        state = tuple(dot(row, point) for row in matrix)
    return state


def advance(state, schedule, ticks):
    """Apply exactly ticks individual steps and return an immutable state."""
    if not ticks:
        return state
    cycles, tail = divmod(ticks, len(schedule))
    if cycles <= 4:
        for _ in range(cycles):
            state = _literal(state, schedule)
    elif len(state) == 1:
        a, b = 1, 0
        for (row,) in schedule:
            c, e = row
            a, b = c * a, c * b + e
        if a == 1:
            state = (state[0] + cycles * b,)
        else:
            power = pow(a, cycles)
            state = (power * state[0] + ((power - 1) // (a - 1)) * b,)
    else:
        state = _jump(state, schedule, cycles)
    return _literal(state, schedule[:tail]) if tail else state
