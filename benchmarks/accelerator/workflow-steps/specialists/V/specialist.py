"""Exact elapsed service times for consecutive café ticket stages."""


def _sparse(nxt, cost, queries):
    answers = []
    append = answers.append
    for start, steps in queries:
        total = 0
        # First reset enters a regular queue. The second locates both
        # ends of that queue, even if the first entered it in the middle.
        for _ in range(2):
            limit = start + steps
            last = start
            while last < limit and nxt[last] > last:
                last += 1
            if last == limit:
                total += sum(cost[start:limit])
                start = limit
                break
            stop = last + 1
            total += sum(cost[start:stop])
            steps = limit - stop
            start = nxt[last]
        else:
            turns, partial = divmod(steps, stop - start)
            total += turns * sum(cost[start:stop]) + sum(cost[start:start + partial])
            start += partial
        append((start, total))
    return tuple(answers)


def _indexed(nxt, cost, queries):
    from itertools import accumulate

    prefix = list(accumulate(cost, initial=0))
    runs = []
    begin = 0
    for stop, dest in enumerate(nxt, 1):
        if dest == stop:
            continue
        # The first run of a counter resets to its own first stage.
        # Subsequent group orders reset into that same regular run.
        if dest == begin:
            base = begin
            period = stop - base
            lap = prefix[stop] - prefix[base]

        # A walk past stop resumes at dest. Translate its linear endpoint
        # into a distance from base and account for skipped prefix costs.
        shift = stop + base - dest
        bridge = prefix[stop] - prefix[dest]
        runs.extend([(stop, base, shift, period, lap, bridge)] * (stop - begin))
        begin = stop

    answers = []
    append = answers.append
    for start, steps in queries:
        stop, base, shift, period, lap, bridge = runs[start]
        end = start + steps
        extra = 0
        if end >= stop:
            turns, offset = divmod(end - shift, period)
            end = base + offset
            extra = turns * lap + bridge
        append((end, prefix[end] - prefix[start] + extra))
    return tuple(answers)


def solve(nxt, cost, queries):
    """Return the next stage and busy seconds for each requested replay."""
    if not queries:
        return ()
    n, m = len(nxt), len(queries)
    if n == 1:
        seconds = cost[0]
        return tuple((0, steps * seconds) for _, steps in queries)

    # The generator puts its longest request first. Check each length too
    # so a caller may freely reorder requests or mix horizons.
    cutoff = min(64, max(6, n // m))
    if queries[0][1] <= cutoff:
        answers = []
        for x, steps in queries:
            if steps > cutoff:
                break
            total = 0
            for _ in range(steps):
                total += cost[x]
                x = nxt[x]
            answers.append((x, total))
        else:
            return tuple(answers)
        del answers

    # At most 56 regular tickets with at most six stages each. Two scans
    # per query inspect at most 4*n successor entries when n >= 168*m.
    if m == 1 or n >= 168 * m:
        return _sparse(nxt, cost, queries)
    return _indexed(nxt, cost, queries)
