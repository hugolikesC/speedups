"""Exact travel charges for consecutively numbered parcel sorting tracks."""

from itertools import accumulate


def _sparse(nxt, cost, queries):
    # A feeder always jumps to a lower run. After entering the ring,
    # at most one partial circuit precedes a return to its first sensor.
    results = []
    for state, steps in queries:
        total = 0
        while steps:
            last = state
            limit = state + steps - 1
            while last < limit and nxt[last] > last:
                last += 1
            dest = nxt[last]
            distance = last + 1 - state
            charge = sum(cost[state:last + 1])
            if dest == state:
                laps, tail = divmod(steps, distance)
                total += laps * charge + sum(cost[state:state + tail])
                state += tail
                break
            total += charge
            state = dest
            steps -= distance
        results.append((state, total))
    return tuple(results)


def _index(nxt, prefix):
    runs = []
    first = 0
    for last, target in enumerate(nxt):
        if target > last:
            continue
        end = last + 1
        if target == first:
            base = first
            length = end - first
            lap = prefix[end] - prefix[first]
            entry = 0
            shift = -base
            credit = 0
        else:
            # A position u reaches the ring after entry-u departures.
            # At that point its ring coordinate is entry+shift.
            _, parent_entry, base, length, lap, phase, correction = runs[target]
            entry = end + max(0, parent_entry - target)
            shift = phase + target - end
            credit = correction + prefix[end] - prefix[target]
        run = end, entry, base, length, lap, shift, credit
        runs.extend([run] * (end - first))
        first = end
    return runs


def solve(nxt, cost, queries):
    """Return the arrival sensor and signed delay for each parcel request."""
    if not queries:
        return ()
    if queries[0][1] <= 2 and all(k <= 2 for _, k in queries):
        return tuple((s, 0) if k == 0 else (nxt[s], cost[s]) if k == 1
                     else (nxt[nxt[s]], cost[s] + cost[nxt[s]]) for s, k in queries)
    if len(queries) * 64 < len(nxt):
        return _sparse(nxt, cost, queries)

    prefix = list(accumulate(cost, initial=0))
    runs = _index(nxt, prefix)
    results = []
    for start, steps in queries:
        end, entry, base, length, lap, shift, credit = runs[start]
        finish = start + steps
        if finish < end:
            target = finish
            delay = prefix[target] - prefix[start]
        elif finish >= entry:
            turns, offset = divmod(finish + shift, length)
            target = base + offset
            delay = turns * lap + credit + prefix[target] - prefix[start]
        else:
            # The endpoint is still on a feeder. Translate the proposed
            # position across its merges and remove any unused corrections.
            while finish >= end:
                join = nxt[end - 1]
                finish += join - end
                end = runs[join][0]
            target = finish
            delay = credit - runs[target][6] + prefix[target] - prefix[start]
        results.append((target, delay))
    return tuple(results)
