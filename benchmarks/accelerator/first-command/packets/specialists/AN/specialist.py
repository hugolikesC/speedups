"""Batch calculations for the theatre's cart and cue planning schema."""


def _crew(tables):
    # Cart identifiers are zero-based, with at most five carts.
    pieces = [0] * 5
    handling = [0] * 5
    for cart, copies, remove, place in tables["props"]:
        pieces[cart] += copies
        handling[cart] += copies * (remove + place)
    seconds = 0
    for cart, runs, out, back in tables["cues"]:
        seconds += runs * (handling[cart] + pieces[cart] * (out + back))
    return seconds


def _stock(state, schedule, ticks):
    period = len(schedule)
    if ticks < 2 * period:
        for t in range(ticks):
            state = [state[row.index(1)] + row[-1] for row in schedule[t % period]]
        return tuple(state)

    # Each matrix selects one predecessor and adds a constant. Preserve
    # the composed prefix for the moves left over after complete periods.
    rounds, tail = divmod(ticks, period)
    count = len(state)
    source = range(count)
    offset = [0] * count
    for step, matrix in enumerate(schedule, 1):
        perm, gains = [], []
        for row in matrix:
            j = row.index(1)
            perm.append(source[j])
            gains.append(offset[j] + row[-1])
        source, offset = perm, gains
        if step == tail:
            partial, increments = source, offset

    result = [None] * count
    for first, following in enumerate(source):
        if result[first] is not None:
            continue
        if first == following:
            result[first] = state[first] + rounds * offset[first]
            continue
        size = 1
        gain = offset[first]
        j = following
        while j != first:
            gain += offset[j]
            j = source[j]
            size += 1
        laps, left = divmod(rounds, size)
        gain *= laps
        for _ in range(left):
            gain += offset[j]
            j = source[j]

        # A one-position shift of the same window drops its first
        # increment and picks up the increment at the old endpoint.
        i = first
        while True:
            result[i] = state[j] + gain
            if source[i] == first:
                break
            gain += offset[j] - offset[i]
            i, j = source[i], source[j]
    if tail:
        return tuple(result[j] + delta for j, delta in zip(partial, increments))
    return tuple(result)


def _timing(nxt, cost, queries):
    # Only the final cue jumps back. All others can use a later cue's
    # already known distance and total through that final departure.
    n = len(nxt)
    distance = [1] * n
    suffix = list(cost)
    for i in range(n - 2, -1, -1):
        j = nxt[i]
        distance[i] += distance[j]
        suffix[i] += suffix[j]

    head = nxt[-1]
    period = distance[head]
    lap = suffix[head]
    cycle = [head]
    while cycle[-1] != n - 1:
        cycle.append(nxt[cycle[-1]])

    replies = []
    for start, ticks in queries:
        extra = ticks - distance[start]
        if extra >= 0:
            rounds, tail = divmod(extra, period)
            end = cycle[tail]
            total = suffix[start] + (rounds + 1) * lap - suffix[end]
        else:
            # A short walk can stop before encountering any retake.
            end = start
            for _ in range(ticks):
                end = nxt[end]
            total = suffix[start] - suffix[end]
        replies.append((end, total))
    return tuple(replies)


def solve(jobs):
    answers = []
    for kind, _, data in jobs:
        if kind == "sum":
            answer = _crew(data)
        elif kind == "ranges":
            # There are n(n+1)/2 stretches. Together they contain
            # n(n+1)(n+2)/6 individual changes.
            n = data["n"]
            answer = n * (n + 1) * (3 * data["reset"] + (n + 2) * data["change"]) // 6
        elif kind == "step":
            answer = _stock(*data)
        elif kind == "walk":
            answer = _timing(*data)
        else:
            raise ValueError("unknown planning operation")
        answers.append(answer)
    return tuple(answers)
