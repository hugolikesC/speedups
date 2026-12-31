"""Index only visited gallery trails and share one coordinate per highlights tour."""


def solve(nxt, cost, queries):
    if not queries:
        return ()
    if queries[0][1] == 0 and not any(k for _, k in queries):
        return queries
    # A gallery contains at most 120 clips plus a final remainder of 11.
    # Even touching a new gallery on every query can leave most clips unused.
    find = None
    clips = []
    prefix = []
    paths = []
    result = []
    append = result.append
    for start, steps in queries:
        if steps <= 8:
            # A single short commentary needs no index.
            if steps == 1:
                append((nxt[start], cost[start]))
                continue
            drift = 0
            clip = start
            for _ in range(steps):
                drift += cost[clip]
                clip = nxt[clip]
            append((clip, drift))
            continue

        if find is None:
            if 131 * len(queries) < len(nxt):
                position = {}
                find = position.get
            else:
                position = [None] * len(nxt)
                find = position.__getitem__
        index = find(start)
        if index is None:
            index = len(clips)
            clip = start
            subtotal = 0
            join = None
            while join is None:
                position[clip] = len(clips)
                clips.append(clip)
                prefix.append(subtotal)
                subtotal += cost[clip]
                clip = nxt[clip]
                join = find(clip)
            end = len(clips)
            if join >= index:
                # Anchor at the first wrap, which lies after every trail.
                # The virtual start of a lap can precede a late join.
                base = join
                wrap = end
                period = end - join
                bias = gain = subtotal - prefix[join]
            else:
                # The new end and the old join are the same point.
                # Match both playback coordinates and elapsed drift there.
                _, wrap, bias, base, period, gain, _ = paths[join]
                wrap += end - join
                bias += subtotal - prefix[join]
            paths.extend([(end, wrap, bias, base, period, gain, join)] * (end - index))
        else:
            end, wrap, bias, base, period, gain, join = paths[index]

        target = index + steps
        if target < end:
            drift = prefix[target] - prefix[index]
        elif target >= wrap:
            laps, offset = divmod(target - wrap, period)
            target = base + offset
            drift = bias + laps * gain + prefix[target] - prefix[index]
        else:
            # Still before the first wrap. Each jump crosses a distinct path
            # within the same small gallery and retains the same coordinate.
            relative = target - wrap
            drift = bias - prefix[index]
            while target >= end:
                end, wrap, bias, _, _, _, join = paths[join]
                target = wrap + relative
            drift += prefix[target] - bias
        append((clips[target], drift))
    return tuple(result)
