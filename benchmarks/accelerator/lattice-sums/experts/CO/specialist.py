"""Count the tile checks from the frames where the two clocks tick.

Work per panel until the final multiplication. While the clocks differ
by less than one beat, their indices are equal or adjacent. The order of
their continuous readings fixes which clock can lead. It changes once.
After a full beat of separation the square is checked on every frame.
This takes at most one cubic sum per clock in each of two intervals
and one more for the tail, with no iteration over frames or beats.
"""


def _ticks(count, rate, remainder, divisor, start, bias, cubic):
    """Sum time(i) * ((start+i)**2 + bias) for a positive tick count."""
    # From the initial phase remainder, tick i occurs at frame
    # ceil(((i+1)*divisor - remainder) / rate), counted from frame zero.
    offset = divisor - remainder + rate - 1
    constant = start*start + bias
    if count <= 3:
        result = constant * (offset // rate)
        if count > 1:
            result += (constant+2*start+1) * ((offset+divisor) // rate)
        if count == 3:
            result += (constant+4*start+4) * ((offset+2*divisor) // rate)
        return result
    # Use the nearest integer frame spacing. The correction is a
    # staircase of slope at most 1/2, often constant on short runs.
    # Reflecting uses floor(-x/r) = -floor((x+r-1)/r) for integer x.
    step, delta = divmod(divisor, rate)
    first, phase = divmod(offset, rate)
    sign = 1
    if 2*delta > rate:
        step += 1
        delta = rate-delta
        phase = rate-1-phase
        sign = -1
    height = (delta*(count-1)+phase) // rate

    # Start with the staircase at its final height. W and I sum the
    # tick weights and their products with i respectively.
    t = count*(count-1)//2
    s = t*(2*count-1)//3
    W = count*constant + 2*start*t + s
    I = t*(constant+t) + 2*start*s
    value = (first + sign*height)*W + step*I
    if not height:
        return value

    # Level j+1 is missing on a prefix of length
    # L=floor((rate*j+base)/delta). The prefix weight is a cubic in L
    # alone. Six times that weight is A*L + B*L² + 2*L³.
    base = rate-phase+delta-1
    A, B = 6*(constant-start)+1, 6*start-3
    if height <= 2:
        length = base // delta
        loss = length*(A+length*(B+2*length))
        if height == 2:
            length = (base+rate) // delta
            loss += length*(A+length*(B+2*length))
    else:
        loss = cubic(height, rate, base, delta, (0, 0, A, 0, 0, B, 0, 0, 0, 2))
    return value - sign*(loss//6)


def _close(n, a, b, d, p, q, r, side, sign, cubic):
    """One interval with fixed order. Sign is +1 when reference leads."""
    beat, rem = divmod(b, d)
    cue, phase = divmod(q, r)
    beats = (a*(n-1) + rem) // d
    cues = (p*(n-1) + phase) // r
    end = side + beat + beats
    aligned = beat + beats == cue + cues
    checks = n * (2*end-1 if aligned else end*end)

    # Use the final charge throughout, subtracting each jump times the
    # number of frames before it. Let u=side+beat and v=side+cue, and
    # let S(t) sum squares through t. With h=1 if sign<0 and 0 otherwise,
    # the extra over 2*u-1 is sign * (S(u-1-h) - S(v-1-h)).
    # This is zero on alignment and (u-1)^2 on either adjacent mismatch.
    # Thus a reference tick adds 2 + sign*(u-h)^2, and a cue tick adds
    # -sign*(v-h)^2. Simultaneous ticks telescope with the same formula.
    base = side - (sign < 0)
    if beats:
        checks -= sign * _ticks(beats, a, rem, d, base+beat, 2*sign, cubic)
    if cues:
        checks += sign * _ticks(cues, p, phase, r, base+cue, 0, cubic)
    return checks


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if not n:
        return 0
    a, b, d = left
    p, q, r = right
    if n == 1:
        # Initial phases are strictly between beats -1 and 1.
        c = yes if (b < 0) != (q < 0) else no
        return c[0]-c[2]+c[5] if b < 0 else c[0]
    panels = yes[5]
    side = yes[2] // no[2]
    # Both clocks use the same divisor. The starting lead shrinks by
    # drift ticks per frame, reaches zero, then grows in reverse.
    sign = 1 if b > q else -1
    gap, drift = abs(b-q), abs(a-p)
    # The reference clock and every reference phase are exact multiples
    # of 1000 ticks, including after jumping to either interval boundary.
    a, b, d = a//1000, b//1000, d//1000
    first = gap // drift + 1
    if n <= first:
        return panels * _close(n, a, b, d, p, q, r, side, sign, cubic)

    # Equality belongs to the first interval. Exactly one beat apart is
    # already in the unconditional tail, irrespective of rounding.
    stop = min(n, (gap+r-1) // drift + 1)
    checks = _close(first, a, b, d, p, q, r, side, sign, cubic)
    checks += _close(stop-first, a, b+a*first, d, p, q+p*first, r,
                     side, -sign, cubic)
    result = panels * checks
    if n > stop:
        # The full charge already includes the panel count and depends
        # only on the reference index, so shift its intercept once.
        result += cubic(n-stop, a, b+a*stop, d, yes)
    return result
