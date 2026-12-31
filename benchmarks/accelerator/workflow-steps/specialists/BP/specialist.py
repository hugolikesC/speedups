"""Exact walks on metering circuits with short verification streets."""


def solve(nxt, cost, queries):
    if not queries:
        return ()
    if queries[0][1] == 0 and not any(k for _, k in queries):
        # The immutable (start, 0) requests are already the answers.
        return queries
    n, m = len(nxt), len(queries)
    if n == 1:
        charge = cost[0]
        return tuple((0, steps * charge) for _, steps in queries)

    # Short jobs need no route discovery. Each start can visit at most
    # 279 distinct stops, so a sparse index can be enough even for long jobs.
    cutoff = min(128, 4 + n // m)
    sparse = 6 * 279 * m < n
    slot = None
    answers = []
    emit = answers.append
    for start, steps in queries:
        if steps <= cutoff:
            if steps == 1:
                emit((nxt[start], cost[start]))
                continue
            x = start
            seconds = 0
            for _ in range(steps):
                seconds += cost[x]
                x = nxt[x]
            emit((x, seconds))
            continue

        if slot is None:
            slot = {} if sparse else [-1] * n
            route = []
            prefix = [0]
            runs = []

        i = slot.get(start, -1) if sparse else slot[start]
        if i < 0:
            i = len(route)
            x = start
            seconds = prefix[-1]
            while True:
                slot[x] = len(route)
                route.append(x)
                seconds += cost[x]
                prefix.append(seconds)
                x = nxt[x]
                join = slot.get(x, -1) if sparse else slot[x]
                if join >= 0:
                    break

            end = len(route)
            if join >= i:
                # First visit to this district. Its circuit occupies [join, end).
                run = (end, join, end - join, prefix[end] - prefix[join], join, 0)
            else:
                # A newly found verification street ends in an indexed run.
                # Align its position and cost at the two slots for the join.
                _, base, period, gain, origin, credit = runs[join]
                run = (end, base, period, gain, origin + end - join,
                       credit + prefix[end] - prefix[join])
            runs.extend([run] * (end - i))
        else:
            run = runs[i]

        target = i + steps
        if target < run[0]:
            emit((route[target], prefix[target] - prefix[i]))
            continue

        end, base, period, gain, origin, credit = run
        if steps < 20 and origin != base:
            # The join might be partway down a previously indexed street.
            # Finish just the residual before assuming the circuit was reached.
            x = nxt[route[end - 1]]
            seconds = prefix[end] - prefix[i]
            for _ in range(target - end):
                seconds += cost[x]
                x = nxt[x]
            emit((x, seconds))
            continue

        turns, phase = divmod(target - origin, period)
        dest = base + phase
        emit((route[dest], prefix[dest] - prefix[i] + credit + turns * gain))
    return tuple(answers)
