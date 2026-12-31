"""Exact detent and energy calculations for clockwork lighting scenes."""

from itertools import accumulate


def _local(nxt, cost, start, steps):
    """Read only the current strip and ring for a sparse rehearsal."""
    end = start + steps
    last = start
    while last < end and nxt[last] == last + 1:
        last += 1
    if last == end:
        return end, sum(cost[start:end])

    # Every link other than an increment by one lands on the ring.
    cue = nxt[last]
    total = sum(cost[start:last + 1])
    remaining = end - last - 1
    if not remaining:
        return cue, total

    if nxt[cue] == cue - 1 or nxt[cue] > cue + 1:
        low = cue
        while nxt[low] == low - 1:
            low -= 1
        high = nxt[low]
        charges = cost[low:high + 1][::-1]
        phase = high - cue
        turns, final = divmod(phase + remaining, len(charges))
        dest = high - final
    else:
        high = cue
        while nxt[high] == high + 1:
            high += 1
        low = nxt[high]
        charges = cost[low:high + 1]
        phase = cue - low
        turns, final = divmod(phase + remaining, len(charges))
        dest = low + final
    return dest, total + turns * sum(charges) + sum(charges[:final]) - sum(charges[:phase])


def _layout(nxt, prefix):
    """Give each contiguous block one shared description of its ring."""
    index = [None] * len(nxt)
    first = 0
    while first < len(nxt):
        # A backwards ring starts by jumping directly to its last label.
        # One- and two-state rings can always be read forwards.
        reverse = nxt[first] > first + 1
        if reverse:
            stop = nxt[first] + 1
            jump = first
        else:
            last = first
            while nxt[last] == last + 1:
                last += 1
            stop = last + 1
            jump = nxt[last]
        if jump == first:
            # Each ring precedes all its opening strips in the table.
            ring = first, stop - first, prefix[stop] - prefix[first], reverse
            cut = 0
        else:
            cut = stop
        index[first:stop] = [(cut, jump, *ring)] * (stop - first)
        first = stop
    return index


def solve(nxt, cost, queries):
    if not queries:
        return ()
    if queries[0][1] == 0 and all(k == 0 for _, k in queries):
        return queries
    # Cap the total literal work by a small multiple of the batch size
    # plus a quarter of the table. Check the whole batch before choosing.
    limit = min(32, 4 + len(nxt) // (4 * len(queries)))
    if queries[0][1] <= limit and all(k <= limit for _, k in queries):
        short = []
        for cue, ticks in queries:
            total = 0
            for _ in range(ticks):
                total += cost[cue]
                cue = nxt[cue]
            short.append((cue, total))
        return tuple(short)
    if len(queries) == 1 or len(queries) * 256 <= len(nxt):
        return tuple(_local(nxt, cost, s, k) for s, k in queries)

    prefix = list(accumulate(cost, initial=0))
    index = _layout(nxt, prefix)
    answers = []
    for start, steps in queries:
        cut, jump, base, length, gain, reverse = index[start]
        total = 0
        if cut:
            end = start + steps
            if end < cut:
                answers.append((end, prefix[end] - prefix[start]))
                continue
            total = prefix[cut] - prefix[start]
            start = jump
            steps = end - cut

        if reverse:
            # The departing state is charged. A backwards partial turn
            # therefore uses prefix boundaries one past the two labels.
            wraps, offset = divmod(start - base - steps, length)
            dest = base + offset
            total += prefix[start + 1] - prefix[dest + 1] - wraps * gain
        else:
            wraps, offset = divmod(start - base + steps, length)
            dest = base + offset
            total += wraps * gain + prefix[dest] - prefix[start]
        answers.append((dest, total))
    return tuple(answers)
