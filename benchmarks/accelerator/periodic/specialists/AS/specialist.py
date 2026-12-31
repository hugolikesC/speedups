"""Count tray movements and changeover holds without replaying shifts."""


def _kits(schedule, phase, elapsed, opening, opening_age):
    """Kit inventory after elapsed days, with phase indexing the last day."""
    if not elapsed:
        return opening, opening_age
    step = schedule[phase]
    count = step[0][7]
    age = step[2][7]
    if not step[6][0]:
        # Only an assembly changeover retains the preceding batch.
        if elapsed > 1:
            previous = schedule[phase - 1]
            opening = previous[0][7]
            opening_age = previous[2][7]
        count += opening
        age += opening_age + opening
    return count, age


def advance(state, schedule, ticks):
    """Return both buffers, their ages, releases, lead days and labor."""
    if not ticks:
        return state
    k0, q0, u0, v0, shipped, lead, labor = state
    cycles, tail = divmod(ticks, len(schedule))

    # Read at most one roster. A day's weight is its number of occurrences.
    # The first affected batch can precede the start of this request.
    receipts = ages = setup = held = 0
    for i, step in enumerate(schedule):
        if i == tail:
            if not cycles:
                break
            prefix_count, prefix_age = receipts, ages
        receipts += step[0][7]
        ages += step[2][7]
        costs = step[6]
        if not costs[7]:
            continue
        visits = cycles + (i < tail)
        setup += visits * costs[7]
        if not costs[0]:
            # Assembly closes for one day. Its backlog is yesterday's input.
            batch = schedule[i - 1][0][7]
            held += visits * batch
            if i == 0:
                held += k0 - batch
        else:
            # The day before an inspection stop is always a normal day.
            # Its assembled batch came in two days before this stop, plus
            # one older delivery if assembly was closed two days before.
            if i < 2:
                held += q0 if i == 0 else k0
                visits -= 1
            prior = schedule[i - 2]
            held += visits * prior[0][7]
            if not prior[6][0]:
                extra = schedule[i - 3][0][7]
                held += visits * extra
                if i == 2:
                    held += k0 - extra
    if cycles:
        receipts = cycles * receipts + prefix_count
        ages = cycles * ages + prefix_age

    # At most four preceding days matter. Negative phase indices wrap
    # within every valid roster, whose shortest length is five.
    last = schedule[tail - 1]
    k = last[0][7]
    u = last[2][7]
    batch, age = _kits(schedule, tail - 2, ticks - 1, k0, u0)
    if not last[6][0]:
        k += batch
        u += age + batch
        q = v = 0
    else:
        q, v = batch, age + batch
        if not last[6][1]:
            if ticks == 1:
                q += q0
                v += v0 + q0
            else:
                old, old_age = _kits(schedule, tail - 3, ticks - 2, k0, u0)
                q += old
                v += old_age + 2 * old

    # Each tray-day is either one service or one changeover hold. Each
    # active station has a constant rate and runs on one of the first two days.
    assembled = k0 + receipts - k
    inspected = q0 + assembled - q
    lead += u0 + v0 + ages + assembled + inspected + held - u - v
    first, second = schedule[0][6], schedule[1][6]
    labor += setup + assembled * (first[0] or second[0]) + inspected * (first[1] or second[1])
    return k, q, u, v, shipped + inspected, lead, labor
