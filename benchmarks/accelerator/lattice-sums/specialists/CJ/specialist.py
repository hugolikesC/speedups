"""Exact seam score for two pixel ramps separated by a small tint.

The generator uses the same odd step and bin width W for both ramps.
W is 8, 16 or 32. The relation is inequality and 0 < abs(tint) < W.
The two cubic quotes differ by a one-bin correction and a crossing fee.
Consequently the loss in either branch is weight times r cubed, where
r is the adjusted pixel modulo W. When the tint is positive, the upper
pixel occupies another bin exactly for r < tint. When it is negative,
the crossing condition is r >= W + tint. Both apply below zero too.

An odd step permutes all residues modulo a power of two. Each full
period therefore costs the same sum of cubes and abs(tint) fees.
No per-pixel data or tables survive the call.
"""


def solve(n, left, rel, right, yes, no, total):
    """Sum full periods in one product and finish at most half a period."""
    if not n:
        return 0
    step, start, width = left
    adjusted = right[1]
    tint = adjusted - start
    # The y^3 coefficient is -weight*W^3. The crossing quote evaluated
    # at x=y=0 includes the cubed, shifted bias as well as the fee.
    weight = -no[9] // (width*width*width)
    bias = adjusted-width if tint > 0 else adjusted+width
    fee = yes[0] - weight*bias*bias*bias
    mask = width - 1
    triangle = width*mask // 2
    period = weight*triangle*triangle + abs(tint)*fee
    whole, tail = divmod(n, width)
    if not tail:
        return whole*period

    if step == 1 or step == -1:
        # In either direction the tail is a single cyclic interval.
        # Unwrap it as whole periods plus two signed prefixes. At t the
        # cube prefix is (t*(t-1)/2)^2. Count just the intersecting fees.
        lo = (adjusted if step == 1 else adjusted+1-tail) & mask
        hi = lo + tail
        if hi >= width:
            hi -= width
            whole += 1
        a = lo*(lo-1)//2
        b = hi*(hi-1)//2
        if tint > 0:
            changes = (hi if hi < tint else tint) - (lo if lo < tint else tint)
        else:
            cut = width+tint
            changes = (hi-cut if hi > cut else 0) - (lo-cut if lo > cut else 0)
        return whole*period + weight*(b*b-a*a) + fee*changes

    # If the unfinished period is mostly present, subtract its missing
    # suffix in reverse, starting one step before the period wraps.
    subtract = 2*tail > width
    if subtract:
        tail = width-tail
        step = -step
        adjusted += step
    r = adjusted & mask
    cubes = changes = 0
    if tint > 0:
        for _ in range(tail):  # at most 16 residues
            cubes += r*r*r
            if r < tint:
                changes += 1
            r = (r+step) & mask
    else:
        cut = width+tint
        for _ in range(tail):
            cubes += r*r*r
            if r >= cut:
                changes += 1
            r = (r+step) & mask
    part = weight*cubes + fee*changes
    return (whole+1)*period - part if subtract else whole*period + part
