"""Tape transfer score by nominal poll offsets.

Drop the common preroll and write x = k*F + h, with F the elapsed tape
frame and h the signed offset in polls. Each flagged point then adds
(F+1)*(1+h*h), before weighting. At fixed h the two floor constraints
are linear in F. Sum a whole interval with one triangular difference.

The fast tape has sign +1 and the slow tape sign -1. Reflecting the
offsets for the slow case swaps which endpoint is included. The integers
fast and slow below account for the strict endpoint in each direction.
"""


def _cost(last):
    """Sum 1+h² over offsets 1 through last."""
    return last + last*(last+1)*(2*last+1)//6


def solve(n, left, rel, right, yes, no, cubic, fourth):
    unit = 1_000_000
    a, b, d = left
    routine = n*no[0]
    weight = yes[7]
    fast = a > unit
    # At the first three polls the tape is in frame zero and the marker
    # is in the preceding frame exactly when the tape is slower.
    if n <= 3:
        if fast:
            return routine
        return routine + weight*(n + (n-1)*n*(2*n-1)//6)

    k = d//unit
    lead = abs(right[1]-b)//unit
    tape = abs(a-unit)
    last = n-1
    if tape*last < unit:
        # Both trims are below one poll. For a faster tape the last
        # lead-1 offsets of each nominal block disagree. For a slower
        # tape, poll zero and offsets 1 through lead-1 disagree.
        if fast:
            if n <= k-lead+1:
                return routine
            complete, rest = divmod(n, k)
            skip = _cost(k-lead)
            tail = _cost(rest-1)-skip if rest > k-lead+1 else 0
            block = _cost(k-1)-skip
            initial = 0
        else:
            complete, rest = divmod(last, k)
            tail = _cost(min(rest, lead-1))
            block = _cost(lead-1)
            initial = 1
        return routine + weight*(initial + (complete+1)*tail + complete*(complete+1)//2*block)

    slow = 1-fast
    marker = abs(right[0]-unit)
    drift = tape + marker
    kt, km = k*tape, k*marker
    # The two drift distances in millionths of a poll are tape*x and
    # lead*unit-marker*x. At their crossing, pivot is the last integer
    # poll boundary on the tape side, including ties only for fast tape.
    pivot = (lead*tape-slow)//drift

    if last*drift >= (lead+k)*unit:
        # At least one full frame now separates the clocks forever.
        # Charge all tape positions, then remove the agreements. With
        # h=-j (fast) or h=k+j (slow), agreement means both distances
        # lie in [j,j+k) polls for fast tape, or (j,j+k] for slow.
        # Such a band must include the crossing, leaving exactly k
        # candidate j values. Every agreement precedes the final poll.
        total = cubic(n, a, 0, d, (1, 0, 1, 1, -2*k, k*k, 0, 1, -2*k, k*k))
        switch = (lead*tape-k*marker-slow)//drift
        twice = 0
        for j in range(pivot-k+1, pivot+1):
            h = -j if fast else k+j
            # Last eligible F. Compare the two upper bounds by cross
            # multiplication once, giving the switch above.
            if j <= switch:
                end = ((j+k)*unit-fast-tape*h)//kt
            else:
                end = ((lead-j)*unit-slow-marker*h)//km
            # Exclude F below zero and before either clock enters.
            if j > 0:
                before = (j*unit-fast-tape*h)//kt
            elif j < lead-k:
                before = ((lead-k-j)*unit-slow-marker*h)//km
            else:
                before = -1
            twice += (end-before)*(end+before+3)*(1+h*h)
        return routine + weight*(total-twice//2)

    # Within one frame of each other, the two labels can differ by at
    # most one. An early disagreement straddles a boundary j before
    # either clock crosses it. The slower tape also disagrees at x=0.
    twice = 2*slow
    for j in range(1, lead):
        h = k-j if fast else j
        if j <= pivot:
            stop = (j*unit-fast)//tape
        else:
            stop = ((lead-j)*unit-slow)//marker
        if stop > last:
            stop = last
        end = (stop-h)//k
        twice += (end+1)*(end+2)*(1+h*h)

    # Late disagreements start once both clocks have crossed j. Only
    # boundaries already crossed at the final poll can contribute. Their
    # count is at most k because drift*last < (lead+k)*unit here.
    low = lead - (marker*last-fast)//unit
    high = (tape*last-slow)//unit
    for j in range(low, high+1):
        h = -j if fast else k+j
        if j <= pivot:
            before = ((lead-j)*unit-slow-marker*h)//km
        else:
            before = (j*unit-fast-tape*h)//kt
        end = (last-h)//k
        twice += (end-before)*(end+before+3)*(1+h*h)
    return routine + weight*(twice//2)
