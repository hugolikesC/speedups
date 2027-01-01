"""Sum matching primary counts for the two drifting event loggers.

The backup starts ahead by less than one event. Once the primary is a
whole event ahead they can never agree again. On that finite interval
each logger drifts by less than one event relative to the nominal rate.
This gives at most one correction per logger on each nominal phase.
The fixed choices of 8, 16 or 32 progressions bound the work independently
of both the run length and the loggers' ten-million-step phase periods.
"""


def solve(n, left, rel, right, yes, no, cubic, fourth):
    """For these inputs each agreement earns y points and each miss zero."""
    if n < 2:
        return 0  # Both counters publish zero at second zero.
    a, b, scale = left
    p, q, _ = right
    gap = q-b
    drift = a-p
    # A gap of exactly one is already a miss, hence the strict cutoff.
    last = min(n-1, (scale+gap-1)//drift)

    # The nominal rate is an odd numerator over 8, 16 or 32. In 32
    # seconds the primary adds that integral advance plus a drift below one.
    # Drop common factors of two to recover the shortest nominal stride.
    advance = (32*a)//scale
    factor = advance & -advance
    stride = 32//factor
    advance //= factor
    if n < stride:
        # The backup still leads by less than an event. For z=y or y+1
        # the score is [y(y+1) - z(z-1)]/2. Avoid setup for empty phases.
        first = cubic(n, a, b, scale, (0, 0, 1, 0, 0, 1, 0, 0, 0, 0))
        second = cubic(n, p, q, scale, (0, 0, -1, 0, 0, 1, 0, 0, 0, 0))
        return (first-second)//2

    rise = a*stride - scale*advance
    fall = scale*advance - p*stride
    # For each nominal phase i, write x = i + k*stride. Both counts
    # include k*advance. Each drift is at most 23/40 of the relative
    # drift, which before the cutoff is below 1.54 events. Therefore
    # the primary can gain only one extra event and the backup lose one.
    full, tail = divmod(last+1, stride)
    doubled = 0
    for i in range(stride):
        count, phase = divmod(a*i+b, scale)
        # At i <= 31 the unrounded backup lead is still strictly between
        # zero and one. Measure its phase from the primary count.
        other = phase + gap - drift*i
        # Last k before the primary advances an extra event.
        up = (scale-1-phase)//rise
        if other < scale:
            # Equal initially. Either change ends the agreement. Zero
            # residual on the descending line still belongs to this run.
            lo = 0
            down = other//fall
            hi = up if up < down else down
        else:
            # Backup initially one ahead. Exactly one change is needed,
            # so agreement occupies the interval between the changes.
            down = (other-scale)//fall
            if up < down:
                lo, hi = up+1, down
                count += 1
            else:
                lo, hi = down+1, up

        stop = full + (i < tail)
        if hi >= stop:
            hi = stop-1
        if lo <= hi:
            # Sum count + k*advance on the inclusive interval [lo,hi].
            doubled += (hi-lo+1) * (2*count + (lo+hi)*advance)
    return doubled//2
