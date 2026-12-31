"""Exact jumps for a repeating schedule of simultaneous affine updates."""

from operator import mul, sub


def _run(state, steps):
    for step in steps:
        # The state is one item shorter than the row, so map stops at the bias.
        state = tuple(sum(map(mul, row, state), row[-1]) for row in step)
    return state


def _extend(state, differences, remaining):
    """Continue constant backward differences using rising binomial weights."""
    result = list(state)
    weight = 1
    for order, vector in enumerate(differences, 1):
        weight = weight * (remaining + order - 1) // order
        for i, x in enumerate(vector):
            result[i] += weight * x
    return tuple(result)


def _image(columns, vector):
    """Apply a linear map to a sparse change, preserving exact cancellations."""
    result = {}
    for source, scale in vector.items():
        for dest, coefficient in columns[source].items():
            value = result.get(dest, 0) + scale * coefficient
            if value:
                result[dest] = value
            else:
                del result[dest]
    return result


def _period_column(schedule, index):
    # A difference between states sees no offsets. Follow one unit change
    # through the original steps in order, using separate simultaneous outputs.
    vector = {index: 1}
    for step in schedule:
        result = {}
        for source, scale in vector.items():
            for dest, row in enumerate(step):
                if row[source]:
                    value = result.get(dest, 0) + scale * row[source]
                    if value:
                        result[dest] = value
                    else:
                        del result[dest]
        vector = result
        if not vector:
            break
    return vector


def _reachable(change, schedule, previous=None):
    """Close the support of the current change under one period or a square."""
    columns = dict.fromkeys(change)
    todo = list(change)
    while todo:
        index = todo.pop()
        if previous is None:
            column = _period_column(schedule, index)
        else:
            column = _image(previous, previous[index])
        columns[index] = column
        for dest in column:
            if dest not in columns:
                columns[dest] = None
                todo.append(dest)
    return columns


def _jump(state, schedule, delta, blocks):
    # Invariant at a block boundary with state x, change v and matrix M.
    # The next block adds v and the following one adds M v.
    current = list(state)
    change = {i: x for i, x in enumerate(delta) if x}
    columns = _reachable(change, schedule)
    while blocks > 1 and change:
        following = _image(columns, change)
        if not following:
            break
        if following == change:
            for i, value in change.items():
                current[i] += blocks * value
            return tuple(current)

        if blocks & 1:
            # Consume the odd block first. Pairing starts at the new phase.
            for i, value in change.items():
                current[i] += value
            change = following
            blocks -= 1
            continue
        blocks //= 2
        for i, value in following.items():
            merged = change.get(i, 0) + value
            if merged:
                change[i] = merged
            else:
                del change[i]
        if blocks > 1 and change:
            columns = _reachable(change, schedule, columns)

    for i, value in change.items():
        current[i] += value
    return tuple(current)


def _periods(state, schedule, count):
    limit = min(8, len(state) + 2)
    if count <= limit:
        for _ in range(count):
            state = _run(state, schedule)
        return state

    # Common fixed points, two-cycles and translations need no history.
    first = _run(state, schedule)
    if first == state:
        return state
    second = _run(first, schedule)
    if second == first:
        return first
    if second == state:
        return first if count & 1 else state
    initial = tuple(map(sub, first, state))
    recent = tuple(map(sub, second, first))
    if initial == recent:
        return tuple(x + count * v for x, v in zip(state, initial))

    # For F(x) = A x + b, all positive-order differences evolve under A.
    # Equal first differences start a repeated sequence of increments.
    history = [state, first, second]
    seen = {initial: 0, recent: 1}
    differences = [recent, tuple(map(sub, recent, initial))]
    state = second
    for done in range(2, limit):
        next_state = _run(state, schedule)
        if next_state == state:
            return state
        delta = tuple(map(sub, next_state, state))
        start = seen.get(delta)
        if start is not None:
            repeats, tail = divmod(count - start, done - start)
            phase = history[start + tail]
            base = history[start]
            return tuple(y + repeats * (x - b) for y, x, b in zip(phase, state, base))
        seen[delta] = done

        # Keep the latest backward difference of each order. If one repeats
        # immediately, it is constant forever. No higher orders are needed.
        diff = delta
        for level, old in enumerate(differences):
            if diff == old:
                return _extend(next_state, differences[:level + 1], count - done - 1)
            differences[level] = diff
            diff = tuple(map(sub, diff, old))
        differences.append(diff)
        history.append(next_state)
        state = next_state

    # Reuse the last observed increment as the first block of the jump.
    return _jump(history[-2], schedule, differences[0], count - limit + 1)


def advance(state, schedule, ticks):
    """Return the state after exactly ticks individual steps."""
    if not ticks:
        return state
    period = len(schedule)
    if ticks <= period:
        return _run(state, schedule[:ticks])
    count, tail = divmod(ticks, period)
    state = _periods(state, schedule, count)
    return _run(state, schedule[:tail]) if tail else state
