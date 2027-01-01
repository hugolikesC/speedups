"""Count conveyor discrepancies at individual millimetre boundaries.

Subtract the commanded position v*x. In sixteenths the two remaining
phases are m=(b-fall*x)/M and e=(q+rise*x)/E. They move in opposite
directions. Their common value C at the real crossing is always between
them. Thus if the two bins agree, they are also the bin for v*x+C.
Replacing C by its floor u preserves this bin since v*x is integral.

An integer k is a bin boundary at sample x exactly when v*x+k is a
multiple of 16. Odd v makes this a single residue class of x. For
s = (inverse(v)*k-1) mod 16 its population in [0,t) is (t+s)//16.
The initial gap spans at most five boundaries. Once the opposite gap
reaches sixteen sixteenths, agreement becomes permanently impossible.
No calculation traverses a sensor period.
"""


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if n == 0:
        return 0
    if n == 1:
        # Opposite signs and a midpoint eight units from the origin.
        return no[0]

    a, b, d = left
    p, q, r = right
    v = -yes[1] // 16
    if n == 2:
        # At x=1 the command lies at least 3 units from either mark.
        # Both offsets are below 2.501 units, so the bins agree.
        error = 8 - abs(v)
        return no[0] + error*error
    extra = no[5] // 256 - 1
    if b < 0:
        # Reflect both bins by j -> -j-1 and reverse command. This
        # negates midpoint errors exactly, including on grid boundaries.
        a, b, p, q, v = -a, -b-1, -p, -q-1, -v

    M, E = d // 16, r // 16
    fall = v*M - a
    rise = p - v*E
    speed = fall*E + rise*M
    cross = b*rise + q*fall
    u = cross // speed
    inverse = v*v*v & 15  # v**4 is 1 modulo 16 for odd v.
    high, low = b // M, q // E
    last = n - 1
    gap = last*speed - (b*E - q*M)
    # First x with m < k or e >= k, respectively, is obtained by
    # dividing exit_m - k*M by fall or enter_e + k*E by rise.
    exit_m = b + fall
    enter_e = rise - 1 - q

    if gap >= 16*M*E:
        # All possible agreements have finished. Price every sample as
        # a disagreement, then deduct the overcharge on the equal bins.
        score = cubic(n, *left, no)
        # At separation e=m+16, floor(m) is the pivot below. It decides
        # which sensor leaves each common bin first.
        pivot = (cross - 16*fall*E) // speed
        for k in range(u-15, u+1):
            # The common bin is [k,k+16) in relative coordinates. Both
            # phases must be in it. Initially only one can be outside.
            if k > low:
                first = (enter_e + k*E) // rise
            elif k + 16 <= high:
                first = (exit_m - (k+16)*M) // fall
            else:
                first = 0
            if k <= pivot:
                stop = (enter_e + (k+16)*E) // rise
            else:
                stop = (exit_m - k*M) // fall
            s = (inverse*k - 1) & 15
            count = ((stop+s) >> 4) - ((first+s) >> 4)
            error = k + 8
            score -= count * (256 + extra*error*error)
        return score

    # The gap stays below one bin. Begin with the common phase C.
    # Its 16 possible midpoint errors are u-7 through u+8 once each
    # per block. Their squared sum is 344 + 16*u*(u+1).
    blocks, tail = divmod(n, 16)
    cycle = 344 + 16*u*(u+1)
    score = blocks * cycle
    if tail <= 8:
        for j in range(tail):
            error = u + 8 - ((v*j + u) & 15)
            score += error*error
    else:
        score += cycle
        for j in range(tail, 16):
            error = u + 8 - ((v*j + u) & 15)
            score -= error*error

    # At most one boundary separates the bins at any sample. Before
    # crossing, a disagreement at k means e < k <= m, a prefix. The
    # meter error is k+8. If C < k the baseline used k-8 instead, so
    # the difference in squares adds 32*k to the usual surcharge.
    for k in range(low+1, high+1):
        error = k + 8
        cost = 256 + extra*error*error
        if k <= u:
            stop = (enter_e + k*E) // rise
        else:
            stop = (exit_m - k*M) // fall
            cost += 32*k
        if stop > n:
            stop = n
        score += ((stop + ((inverse*k - 1) & 15)) >> 4) * cost
    if gap <= 0:
        return score

    # After crossing the condition m < k <= e gives a suffix. The
    # meter now uses k-8. The last gap contains at most 16 integers.
    bottom = (b - fall*last) // M
    top = (q + rise*last) // E
    for k in range(bottom+1, top+1):
        error = k - 8
        cost = 256 + extra*error*error
        if k <= u:
            first = (exit_m - k*M) // fall
            cost -= 32*k
        else:
            first = (enter_e + k*E) // rise
        s = (inverse*k - 1) & 15
        score += (((n+s) >> 4) - ((first+s) >> 4)) * cost
    return score
