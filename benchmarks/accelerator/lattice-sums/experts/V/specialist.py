"""Sum subtitle review scores by lag instead of by frame or clock period.

Write nominal speed as m/h frames per tick and one lag unit as g = 50/h
subframes. Both possible speeds have h = m*c + 1 for a small integer c.
For a fixed integer lag w = m*x - h*y, every candidate (tick, frame) pair
has the unique form x = h*k - c*w, y = m*k - w. The score depends on w
and on whether the preview also chose this y.

The initial gap is at most 0.440000001 frame. It drifts across zero at
at least 0.000002199 frame per tick, so only the first 655000 ticks can
possibly agree. The importer falls behind nominal speed by less than
0.0000022 frame per tick. Its unrounded lag therefore grows by less than
1.441 frames before the last possible agreement. Including rounding, at
most h + ceil(1.441*h) <= 62 lag bins need consideration. There is no
scan of either clock period.
"""


def _cubes(first, step, count):
    """Sum cubes of an arithmetic progression by centering its terms."""
    twice_mean = 2*first + step*(count-1)
    return count*twice_mean*(twice_mean**2 + step*step*(count*count-1)) // 8


def _steady(n, m, h, g, low, other, margin):
    # With both rounded lag bounds fixed, each block of h ticks visits
    # low..low+h-1 exactly once. The clocks agree on the intersection
    # with other..other+h-1. Sum entire blocks by three power sums.
    blocks, extra = divmod(n, h)
    if extra*2 > h:
        blocks += 1
        first, end, sign = extra, h, -1
    else:
        first, end, sign = 0, extra, 1
    score = 0
    if blocks:
        agreed = h - abs(other-low)
        start = g*max(low, other) + margin
        per_block = 2*_cubes(g*low+margin+50, g, h)
        per_block += _cubes(start, g, agreed) - 2*_cubes(start+50, g, agreed)
        score = blocks*per_block
    # Add or remove at most twelve residual ticks.
    tail = 0
    for x in range(first, end):
        w = low + (m*x-low) % h
        value = g*w + margin
        tail += value**3 if other <= w < other+h else 2*(value+50)**3
    return score + sign*tail


def solve(n, left, rel, right, yes, no, cubic, fourth):
    """Price the two possible scores at each reachable subtitle lag."""
    if not n:
        return 0
    a, b, d = left
    p, q, r = right
    margin = no[5] // 7500
    if n <= 3:
        # The initial subtitle frame is -1 and the preview is -1 or 0.
        score = (margin+50)**3 if q < 0 else 2*(margin+100)**3
        if n == 1:
            return score
        step = no[8] // 7500
        y = (a+b) // d
        value = step + margin - 50*y
        score += value**3 if y == (p+q)//r else 2*(value+50)**3
        if n == 3:
            y = (2*a+b) // d
            value = 2*step + margin - 50*y
            score += value**3 if y == (2*p+q)//r else 2*(value+50)**3
        return score
    if no[8] == 12*7500:
        m, h, c, g = 6, 25, 4, 2
    else:
        m, h, c, g = 3, 10, 3, 5

    # Once the absolute real gap reaches one, all later frames differ.
    # In that case pay two renders everywhere and correct matches only.
    # Closing the initial gap and moving a full frame beyond it takes
    # at least r/3501 ticks, even including the rate rounding error.
    whole = True
    if n > r // 3501:
        drift = abs(a*r-p*d)
        limit = (d*r + abs(b*r-q*d) + drift-1) // drift
        whole = n <= limit
    if whole:
        score = 0
    else:
        score = cubic(n, a, b, d, yes)
        n = limit

    # A clock with real frame U picks the lag congruent to m*x mod h
    # in [ceil(m*x-h*U), ceil(m*x-h*U)+h). The lower bound is monotone.
    da, dp = m*d-h*a, m*r-h*p
    low = -(h*b // d)
    last = -((h*b-da*(n-1)) // d)
    if low == last and whole:
        other = -(h*q // r)
        if other == -((h*q-dp*(n-1)) // r):
            return _steady(n, m, h, g, low, other, margin)

    # A candidate is a subtitle frame iff 0 <= (d-c*a)*w+b-da*k < d.
    # The preview has the analogous test. Its nominal rate shortfall
    # before the adjustment is at most 2196 billionths. The adjustment
    # is at least 2200, so dp cannot vanish. For an increasing residual
    # R use r-1-R to make both tests decrease in k.
    left_step, right_step = d-c*a, r-c*p
    if dp < 0:
        dp, right_step, q = -dp, -right_step, r-1-q
    for w in range(low, last+h):
        # Intervals use lo < k <= hi. Begin with the tick range.
        offset = c*w-1
        lo, hi = offset // h, (offset+n) // h
        if w >= low+h:
            bound = (left_step*w + b - d) // da
            if bound > lo:
                lo = bound
        if w < last:
            bound = (left_step*w + b) // da
            if bound < hi:
                hi = bound
        if hi <= lo:
            continue
        value = g*w + margin
        both = 2*(value+50)**3
        if whole:
            score += (hi-lo)*both

        # The overlap counts exactly the one-render corrections.
        phase = right_step*w + q
        begin = (phase-r) // dp
        end = phase // dp
        if begin > lo:
            lo = begin
        if end < hi:
            hi = end
        if lo < hi:
            score += (hi-lo)*(value**3-both)
    return score
