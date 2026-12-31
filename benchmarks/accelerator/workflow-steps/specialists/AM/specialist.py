"""Lazy indexing for recurring press rotations and consecutive rush runs."""


def _index(start, nxt, cost, slots, sparse):
    # An unrecorded edge that skips ticket numbers always lands on the
    # normal rotation. An already recorded successor is also a valid anchor.
    last = start
    while True:
        anchor = nxt[last]
        known = slots.get(anchor) if sparse else slots[anchor]
        if known is not None or anchor != last + 1:
            break
        last = anchor

    if known is None:
        ring = []
        prefix = [0]
        ticket = anchor
        total = 0
        while True:
            slots[ticket] = (ring, prefix, len(ring), total, 0)
            ring.append(ticket)
            total += cost[ticket]
            prefix.append(total)
            ticket = nxt[ticket]
            if ticket == anchor:
                break
        # The initial consecutive run may itself have been on this ring.
        recorded = slots.get(start) if sparse else slots[start]
        if recorded is not None:
            return recorded
        known = slots[anchor]

    # Only consecutive rush tickets remain. Extend the entry's phase and
    # prefix backwards. Both increase by the correct amount on each step.
    ring, prefix, phase, base, remaining = known
    for ticket in range(last, start - 1, -1):
        phase -= 1
        base -= cost[ticket]
        remaining += 1
        slots[ticket] = ring, prefix, phase, base, remaining
    return slots[start]


def solve(nxt, cost, queries):
    """Return the next job and signed sheets saved for each dispatch count."""
    if not queries:
        return ()
    # For sparse requests a full list can dwarf all the presses visited.
    sparse = len(nxt) > 1280 * len(queries)
    cutoff = min(32, max(4, len(nxt) // len(queries)))
    slots = None
    answers = []
    for start, steps in queries:
        if steps <= cutoff:
            ticket = start
            sheets = 0
            for _ in range(steps):
                sheets += cost[ticket]
                ticket = nxt[ticket]
            answers.append((ticket, sheets))
            continue
        if slots is None:
            slots = {} if sparse else [None] * len(nxt)
        record = slots.get(start) if sparse else slots[start]
        if record is None:
            record = _index(start, nxt, cost, slots, sparse)
        ring, prefix, phase, base, remaining = record
        if steps < remaining:
            ticket = start + steps
            answers.append((ticket, slots[ticket][3] - base))
        else:
            turns, offset = divmod(phase + steps, len(ring))
            answers.append((ring[offset], turns * prefix[-1] + prefix[offset] - base))
    return tuple(answers)
