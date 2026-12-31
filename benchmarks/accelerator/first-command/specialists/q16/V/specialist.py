"""Exact signed totals on contiguous cabinet calendars with countdown holds."""

from itertools import accumulate


def _period(nxt, base):
    # A short final remainder is attached to the preceding calendar as
    # holds, so only a standalone coarse calendar can be shorter than 24.
    if len(nxt) - base < 24:
        return len(nxt) - base
    if nxt[base + 23] == base:
        return 24
    if nxt[base + 47] == base:
        return 48
    if nxt[base + 167] == base:
        return 168
    return 336


def _few(nxt, cost, queries):
    # When even the longest calendar per request would cover little of the
    # graph, build prefix sums only for calendars reached by this batch.
    schedules = {}
    answers = []
    for state, steps in queries:
        charge = 0
        # At most eight hold departures and one calendar wrap.
        while steps and nxt[state] < state:
            charge += cost[state]
            state = nxt[state]
            steps -= 1
        if steps:
            # The first wrap is within this window. No later successor
            # can point below the base of the current calendar.
            base = min(nxt[state:state+336])
            prefix = schedules.get(base)
            if prefix is None:
                length = _period(nxt, base)
                prefix = tuple(accumulate(cost[base:base+length], initial=0))
                schedules[base] = prefix
            turns, phase = divmod(state-base+steps, len(prefix)-1)
            charge += turns * prefix[-1] + prefix[phase] - prefix[state-base]
            state = base + phase
        answers.append((state, charge))
    return tuple(answers)


def solve(nxt, cost, queries):
    if not queries:
        return ()
    if queries[0][1] <= 1 and all(t <= 1 for _, t in queries):
        return tuple((nxt[x], cost[x]) if t else (x, 0) for x, t in queries)
    n = len(nxt)
    if 336 * len(queries) < n:
        return _few(nxt, cost, queries)

    prefix = list(accumulate(cost, initial=0))
    plan = []
    base = 0
    while base < n:
        length = _period(nxt, base)
        end = base + length
        lap = prefix[end] - prefix[base]
        # Ordinary phases all share this record.
        plan.extend([(base, length, lap, 0, 0, 0)] * length)
        i = end
        while i < n and nxt[i] < i:
            if nxt[i] < end:
                first, resume = i, nxt[i]
            distance = i - first + 1
            # A virtual phase and prefix incorporate the whole countdown.
            plan.append((base, length, lap, distance, resume-distance,
                         prefix[resume] - distance*cost[i]))
            i += 1
        base = i

    answers = []
    append = answers.append
    for state, steps in queries:
        base, length, lap, distance, phase, before = plan[state]
        if not distance:
            phase, before = state, prefix[state]
        elif steps < distance:
            append((state-steps, steps*cost[state]))
            continue
        turns, offset = divmod(phase-base+steps, length)
        target = base + offset
        append((target, turns*lap + prefix[target] - before))
    return tuple(answers)
