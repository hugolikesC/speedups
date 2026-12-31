"""Elapsed seconds on consecutive shelving rounds with short intake branches."""

from itertools import accumulate


def _section(nxt, cost, start):
    # At most three return stops and a lift precede the shelving round.
    # These four lookups only locate the round. They do not charge the walk.
    last = nxt[nxt[nxt[nxt[start]]]]
    while (following := nxt[last]) > last:
        last = following
    desk = following
    lift = last + 1
    length = lift - desk

    # At most eight intake states, including the lift. A few extra prefix
    # entries may belong to the next section and will never be queried.
    limit = min(len(nxt), lift + 8)
    prefix = tuple(accumulate(cost[desk:limit], initial=0))
    lap = prefix[length]
    # In every descriptor, start minus origin is the initial position
    # relative to the desk. It is negative on an incoming branch.
    slots = [(desk, length, lap, prefix, desk, 0)] * length
    if lift < limit:
        slots.append((desk, length, lap, prefix, lift + 1, prefix[length + 1]))
        begin = lift + 1
        for end in range(begin, limit):
            # Only the ends of branches in this section lead to its lift.
            if nxt[end] == lift:
                credit = prefix[end + 1 - desk] + cost[lift]
                branch = (desk, length, lap, prefix, end + 2, credit)
                slots.extend([branch] * (end + 1 - begin))
                begin = end + 1
    return desk, slots


def solve(nxt, cost, queries):
    """Return one ordered pair per request in the trolley layout."""
    sparse = 256 * len(queries) < len(nxt)
    short = 24 if sparse else 4
    index = None
    answers = []
    for start, steps in queries:
        if steps <= short:
            seconds = 0
            x = start
            for _ in range(steps):
                seconds += cost[x]
                x = nxt[x]
            answers.append((x, seconds))
            continue

        if index is None:
            index = {} if sparse else [None] * len(nxt)
        plan = index.get(start) if sparse else index[start]
        if plan is None:
            base, slots = _section(nxt, cost, start)
            if sparse:
                index.update(enumerate(slots, base))
            else:
                index[base:base + len(slots)] = slots
            plan = slots[start - base]

        desk, length, lap, prefix, origin, credit = plan
        turns, pos = divmod(steps + start - origin, length)
        seconds = turns * lap + prefix[pos] + credit - prefix[start - desk]
        answers.append((desk + pos, seconds))
    return tuple(answers)
