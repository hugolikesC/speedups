"""Charge a full run cycle at once, then count sheet crossings in the tail.

The generated run length s is coprime to the sheet capacity m. Each m
checks start in all m slots once. They feed m*s plus 0+...+(m-1) slots
and need m first loads and s-1 extra loads. After each cycle the first
slot repeats, so only the remaining r < m checks need their own sum.
"""


def solve(n, left, rel, right, yes, no, total):
    if not n:
        return 0
    size, used, slots = left
    if n <= 2:
        first = yes[0] if right[1] >= slots else no[0]
        if n == 1:
            return first
        # An exact fill also advances the second start by one sheet.
        sheet, pos = divmod(used + size, slots)
        second = yes[0] if pos + size > slots else no[0]
        return first + second + no[1] + sheet*no[2]

    load = yes[0] - no[0]
    # no[1] is feed time for a whole run and -no[2] for a whole sheet.
    if n >= slots:
        cycles, r = divmod(n, slots)
        cycle = (slots + size - 1)*load + slots*no[1] - no[2]*(slots-1)//2
        cost = cycles * cycle
        if not r:
            return cost
    else:
        cost, r = 0, n

    # Start with unwrapped positions. Each intervening sheet boundary
    # removes a sheet's worth of feed time from later checks.
    cost += r*no[0] + no[1]*(r*(r-1)//2)
    end = used + r*size
    if end <= slots:
        return cost
    crossings, rem = divmod(end, slots)
    if crossings == 1:
        later, extra = divmod(rem, size)
        return cost + no[2]*later + (load if extra else 0)

    # A boundary at an exact run end does not split a run. There is
    # at most one such end in the tail. The possible sizes have fourth
    # power 1 modulo 16, 3 and 5, hence modulo every capacity (all
    # divide 240). Multiplying used + t*size by size³ shows that the
    # first exact fill occurs at t = slots - phase, counting from one.
    phase = (used * size**3) % slots
    cost += load * (crossings - (phase + r >= slots))

    # Boundary j leaves floor((end - j*slots)/size) complete runs
    # after it. Reading the boundaries backwards gives a floor sum
    # with numerator rem + i*slots for 0 <= i < crossings.
    # Remove integral parts, then count the residual crossings the
    # same way. The divisors follow Euclid from a size of at most 23.
    correction = 0
    while crossings > 3:
        slope, step = divmod(slots, size)
        offset, start = divmod(rem, size)
        correction += crossings * (slope*(crossings-1) + 2*offset) // 2
        crossings, rem = divmod(start + step*crossings, size)
        slots, size = size, step
    if crossings:
        correction += rem // size
        if crossings >= 2:
            correction += (rem + slots) // size
            if crossings == 3:
                correction += (rem + 2*slots) // size
    return cost + no[2]*correction
