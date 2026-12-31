"""Seek within consecutive sprite clips and their repeating frames."""

from itertools import accumulate


def _sparse(nxt, cost, queries):
    answers = []
    for start, ticks in queries:
        stop = start + ticks
        last = start
        while last < stop and nxt[last] > last:
            last = nxt[last]
        if last == stop:
            answers.append((stop, sum(cost[start:stop])))
            continue

        # The first backward edge always lands inside a cycle.
        entry = nxt[last]
        distance = sum(cost[start:last + 1])
        remaining = stop - last - 1
        if not remaining or nxt[entry] == entry:
            answers.append((entry, distance + remaining * cost[entry]))
            continue
        tip = last if entry == start else entry
        while nxt[tip] > tip:
            tip = nxt[tip]
        base = nxt[tip]
        size = tip - base + 1

        # The two halves have equal and opposite sway. An odd centre
        # frame has the mean velocity. Entry is at phase zero or halfway.
        velocity = (cost[base] + cost[tip]) // 2
        sway = cost[base] - velocity
        initial = entry - base
        phase = (remaining + initial) % size
        distance += velocity * remaining + sway * (min(phase, size - phase) - initial)
        answers.append((base + phase, distance))
    return tuple(answers)


def solve(nxt, cost, queries):
    if not queries:
        return ()
    if queries[0][1] <= 4 and all(k <= 4 for _, k in queries):
        answers = []
        for frame, ticks in queries:
            total = 0
            for _ in range(ticks):
                total += cost[frame]
                frame = nxt[frame]
            answers.append((frame, total))
        return tuple(answers)
    if len(queries) <= 2 or 16 * len(queries) < len(nxt):
        return _sparse(nxt, cost, queries)

    prefix = list(accumulate(cost, initial=0))
    clips = []
    first = 0
    for end, entry in enumerate(nxt, 1):
        if entry == end:
            continue
        # Only a cycle wraps to the first frame of its own clip.
        if entry == first:
            base = first
            period = end - first
            motion = prefix[end] - prefix[first]
        origin = end - (entry - base)
        skipped = prefix[end] - prefix[entry]
        clip = end, origin, base, period, motion, skipped
        clips.extend([clip] * (end - first))
        first = end

    answers = []
    emit = answers.append
    for start, ticks in queries:
        end, origin, base, period, motion, skipped = clips[start]
        stop = start + ticks
        if stop < end:
            emit((stop, prefix[stop] - prefix[start]))
        else:
            turns, phase = divmod(stop - origin, period)
            final = base + phase
            total = prefix[final] - prefix[start] + skipped + turns * motion
            emit((final, total))
    return tuple(answers)
