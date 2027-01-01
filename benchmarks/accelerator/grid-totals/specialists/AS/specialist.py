"""Squared timing error for the two animation layers.

The generator uses frame durations 20, 24 or 25 ticks. Orient the grid so
the longer duration g is on y. For distinct durations h = g-f divides g,
so the rounding residues along each sloped edge move one step h per
column, forward or backward. Sum complete cycles as a rectangle of two
arithmetic progressions. There is no walk over frames or even residues.

Let z = phase+f*x-g*y. For F(w) = w³-g²w, one sample costs
    24*g*z² = F(2*z+g) - F(2*z-g).
Summing a column leaves two boundary terms. Since F is odd, the upper
boundary can be added by reversing its sign inside F. The two callbacks
are unnecessary because of the step sizes and this particular charge.
"""


def _run(n, w, step, g2):
    """Sum F(w+2*step*i) on [0,n), using minus [n,0) for negative n.

    Reversing the interval preserves its midpoint and variance and
    changes the sign of the factor n.
    """
    mean = w + step*(n-1)
    return n*mean*(mean*mean + step*step*(n*n-1) - g2)


def _steps(n, w, residue, h, period, g2, drift=0):
    """Sum F(w + 2*drift*i - 2*((residue+h*i) % g)).

    Back up to the first index in this residue cycle. In coordinates
    (cycle, position) the argument of F is affine. On a rectangular set
    the third central moment vanishes and the two variances add. Thus
    the average of F is mean*(mean² - g² + 3*variance). Each centered
    progression with increment 2*s and length k contributes s²*(k²-1)
    to three times that variance.
    """
    if not n:
        return 0
    skip = residue // h
    cycles, tail = divmod(n+skip, period)
    step = drift-h
    w -= 2*residue
    if not cycles:
        return _run(n, w, step, g2)
    if not drift:
        # h*period = g, hence 3*variance - g² = -h².
        mean = w + h*(2*skip+1) - h*period
        total = cycles*period*mean*(mean*mean-h*h)
        # The two partial cycles have the same origin. Their prefix
        # difference is a single signed interval from skip to tail.
        if skip != tail:
            total += _run(tail-skip, w, step, g2)
        return total
    w -= 2*step*skip
    jump = drift*period
    mean = w + step*(period-1) + jump*(cycles-1)
    variance3 = step*step*(period*period-1) + jump*jump*(cycles*cycles-1)
    total = cycles*period*mean*(mean*mean + variance3 - g2)
    if skip:
        total -= _run(skip, w, step, g2)
    if tail:
        total += _run(tail, w+2*jump*cycles, step, g2)
    return total


def solve(width, height, rules, c, cubic, fourth):
    if not width or not height:
        return 0
    f, g, budget = rules[2]
    late, early = rules[0][2], rules[1][2]
    phase2 = c[1] // f
    if width == 1 or height == 1:
        # With one frame fixed, the errors form one progression.
        if width == 1:
            step = -g
            n = min(height, min(budget, early)//g+1)
        else:
            step = f
            n = min(width, min(budget, late)//f+1)
        mean2 = phase2 + step*(n-1)
        return n*(3*mean2*mean2 + step*step*(n*n-1))//12
    if f > g:
        # Negate the signed error when exchanging the two layers.
        f, g, width, height = g, f, height, width
        late, early, phase2 = early, late, -phase2

    # max(0, f*x-late) <= g*y <= min(f*x+early, budget-f*x).
    # Stop where the real bounds cross. An empty integer column between
    # them contributes zero because its two boundary terms cancel.
    stop = (budget+late)//(2*f) + 1
    free = late//f + 1
    rise = fall = (budget-early)//(2*f) + 1
    g2 = g*g
    total = 0
    if budget < 240:
        # At budget >= 240 the shorter duration S is at least 150.
        # Each tolerance including phase is then at most 0.39*S and
        # budget <= 1.60*S, so both timestamps are strictly below S.
        # Only short previews can reach the explicit frame limits.
        cap = g*height
        stop = min(stop, width, budget//f+1, (late+cap-g)//f+1)
        free = min(free, stop)
        turn = min(stop, max(0, rise))
        rise = min(turn, max(0, (cap-early+f-1)//f))
        fall = min(stop, max(turn, (budget-cap)//f+1))
        if fall > rise:
            total = _run(fall-rise, 2*(cap-f*rise)-phase2-g, -f, g2)

    # Lower boundary starts at frame zero, then follows f*x-late.
    # Upper boundary rises with f*x+early, then falls with the budget.
    total += _run(free, phase2+g, f, g2)
    left = 2*late + phase2 + g
    right = 2*early - phase2 + g
    end = 2*(budget-2*f*fall) - phase2 + g
    if f == g:
        left -= 2*(late % g)
        right -= 2*(early % g)
        total += (stop-free)*left*(left*left-g2)
        total += rise*right*(right*right-g2)
        total += _run(stop-fall, end-2*(budget % g), -2*f, g2)
    else:
        h = g-f
        period = g//h
        # -f equals h modulo g. Reverse the rising edge so its residue
        # also advances by h. Only the falling edge carries a drift.
        total += _steps(stop-free, left, (late-f*free) % g, h, period, g2)
        total += _steps(rise, right, (early+f*(rise-1)) % g, h, period, g2)
        total += _steps(stop-fall, end, (budget-f*fall) % g, h, period, g2, -2*f)
    return total // (24*g)
