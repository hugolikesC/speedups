"""Advance simultaneous affine updates using sparse rows and exact jumps."""

from operator import mul, sub


def _one(value, schedule, ticks):
    turns, tail = divmod(ticks, len(schedule))
    if turns:
        scale, offset = 1, 0
        for ((a, b),) in schedule:
            scale, offset = a * scale, a * offset + b
        if scale == 1:
            value += turns * offset
        else:
            factor = scale ** turns
            value = factor * value + ((factor - 1) // (scale - 1)) * offset
    for ((a, b),) in schedule[:tail]:
        value = a * value + b
    return (value,)


def _changes(schedule, d):
    program = []
    for step in schedule:
        changed = []
        for i, row in enumerate(step):
            if row[i] == 1 and row.count(0) == d:
                continue
            terms = tuple((j, c) for j, c in enumerate(row[:-1]) if c)
            changed.append((i, (row[-1], terms)))
        program.append(tuple(changed))
    return tuple(program)


def _run(state, program):
    values = list(state)
    for changes in program:
        # A lone assignment cannot affect any other read in this step.
        old = values.copy() if len(changes) > 1 else values
        for i, (total, terms) in changes:
            for j, coefficient in terms:
                total += coefficient * old[j]
            values[i] = total
    return tuple(values)


def _substitute(row, before):
    # Substitute the earlier affine rows only for variables actually read.
    bias, terms = row
    if not terms:
        return row
    if len(terms) == 1 and terms[0][1] == 1:
        other = before[terms[0][0]]
        return (bias + other[0], other[1]) if bias else other
    weights = [0] * len(before)
    for j, c in terms:
        extra, sources = before[j]
        bias += c * extra
        if c == 1:
            for k, v in sources:
                weights[k] += v
        elif c == -1:
            for k, v in sources:
                weights[k] -= v
        else:
            for k, v in sources:
                weights[k] += c * v
    return bias, tuple((k, v) for k, v in enumerate(weights) if v)


def _power(state, program, count):
    identity = [(0, ((i, 1),)) for i in range(len(state))]
    matrix = identity.copy()
    for changes in program:
        before = matrix.copy() if len(changes) > 1 else matrix
        for i, row in changes:
            matrix[i] = _substitute(row, before)

    active = tuple((i, row) for i, row in enumerate(matrix) if row != identity[i])
    while active and count:
        if count & 1:
            state = _run(state, (active,))
        count >>= 1
        if not count:
            break
        squared = matrix.copy()
        for i, row in active:
            squared[i] = _substitute(row, matrix)
        matrix = squared
        active = tuple((i, matrix[i]) for i, _ in active if matrix[i] != identity[i])
    return state


def _extend(state, differences, distance):
    # Backward differences at the newest observation give the next values
    # with rising binomial coefficients whenever the next difference is zero.
    result = list(state)
    weight = 1
    for order, vector in enumerate(differences, 1):
        weight = weight * (distance + order - 1) // order
        for j, change in enumerate(vector):
            if change:
                result[j] += weight * change
    return tuple(result)


def _periods(state, program, count):
    history = [state]
    seen = {}
    differences = []
    for i in range(min(count, len(state) + 1)):
        next_state = _run(state, program)
        if i + 1 == count or next_state == state:
            return next_state

        # If F(x) = A x + b, consecutive displacements advance by A.
        # A repeated displacement certifies a cycle, even with nonzero drift.
        delta = tuple(map(sub, next_state, state))
        prior = seen.get(delta)
        if prior is not None:
            cycles, tail = divmod(count - prior, i - prior)
            return tuple(x + cycles * (end - start) for x, end, start in
                         zip(history[prior + tail], state, history[prior]))
        seen[delta] = i
        history.append(next_state)
        state = next_state

        updated = [delta]
        for previous in differences:
            delta = tuple(map(sub, delta, previous))
            if not any(delta):
                return _extend(state, updated, count - i - 1)
            updated.append(delta)
        differences = updated

    remaining = count - len(history) + 1
    if remaining <= 3 or remaining * len(program) <= 2 * len(state):
        return _run(state, program * remaining)

    # An alternating trend may have a constant displacement only on a
    # coarser grid. F raised to any fixed stride is itself affine.
    for stride in range(2, (len(history) - 1) // 2 + 1):
        middle = history[-1 - stride]
        shift = tuple(map(sub, state, middle))
        if shift == tuple(map(sub, middle, history[-1 - 2 * stride])):
            blocks, extra = divmod(remaining, stride)
            jumped = tuple(x + blocks * s for x, s in zip(state, shift))
            return _run(jumped, program * extra) if extra else jumped
    return _power(state, program, remaining)


def advance(state, schedule, ticks):
    if not ticks:
        return state
    d = len(state)
    if d == 1:
        return _one(state[0], schedule, ticks)
    period = len(schedule)
    if ticks <= period:
        # The map stops at the state length, leaving the offset as sum's start.
        for step in schedule[:ticks]:
            state = tuple(state[i] if row[i] == 1 and row.count(0) == d
                          else sum(map(mul, row, state), row[-1])
                          for i, row in enumerate(step))
        return state

    turns, tail = divmod(ticks, period)
    program = _changes(schedule, d)
    if turns <= 3:
        return _run(state, program * turns + program[:tail])
    if not any(program):
        return state
    state = _periods(state, program, turns)
    return _run(state, program[:tail]) if tail else state
