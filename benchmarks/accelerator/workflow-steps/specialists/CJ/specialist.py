"""Exact paper travel for the contiguous return-label printer batches."""

from itertools import accumulate


def _batch(nxt, cost, phase):
    # The caller is already in the repeating batch. Outside the two
    # compressed layouts, printing, presenting and retracting cost
    # at least 76, from 6 to 16, and less than zero respectively.
    if len(nxt) < 3:
        base, stop = 0, len(nxt)
    else:
        amount = cost[phase]
        last = phase + (2 if amount >= 76 else 1 if amount > 0 else 0)
        while nxt[last] > last:
            last += 3
        base, stop = nxt[last], last + 1
    prefix = tuple(accumulate(cost[base:stop], initial=0))
    return base, stop - base, prefix[-1], prefix


def solve(nxt, cost, queries):
    """Return the next phase and signed millimetres for each forecast."""
    if not queries:
        return ()
    # At most 66 phases per batch. Sparse jobs need no state-sized array.
    sparse = 66 * len(queries) < len(nxt)
    batches = None
    replies = []
    for start, steps in queries:
        if steps == 0:
            replies.append((start, 0))
            continue
        second = nxt[start]
        if steps == 1:
            replies.append((second, cost[start]))
            continue

        # Any setup action reaches alignment and then the batch. From a
        # regular phase these same two steps simply advance within the loop.
        phase = nxt[second]
        paid = cost[start] + cost[second]
        if steps <= 6:
            for _ in range(2, steps):
                paid += cost[phase]
                phase = nxt[phase]
            replies.append((phase, paid))
            continue

        if batches is None:
            batches = {} if sparse else [None] * len(nxt)
        record = batches.get(phase) if sparse else batches[phase]
        if record is None:
            record = _batch(nxt, cost, phase)
            base, period, gain, prefix = record
            if sparse:
                batches[phase] = record
            else:
                batches[base:base + period] = [record] * period
        else:
            base, period, gain, prefix = record

        offset = phase - base
        laps, final = divmod(offset + steps - 2, period)
        movement = paid + laps * gain + prefix[final] - prefix[offset]
        replies.append((base + final, movement))
    return tuple(replies)
