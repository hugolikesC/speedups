"""Sum the fade error at source changes by exchanging the two clocks.

The generated lines have 0 < a < d and 0 <= b < d. They give the
source indices at this tick and the previous one. Repeats cost zero.
Every source index j from 1 through the last index appears for the
first time at exactly one output tick

    t(j) = ceil((d*j-b)/a) = floor((d*j+a-1-b)/a).

Index zero contributes at tick zero only if b < a. For larger b its
first tick precedes the window. At a first tick the delay is
a*t(j)+b-d*j, weighted after squaring by either j+1 or t(j)+1.
"""


def solve(n, left, rel, right, yes, no, total):
    a, b, d = left
    if not n:
        return 0
    if n == 1:
        return yes[0] if b < a else 0

    # Only a source-index ramp has a nonzero y³ coefficient.
    source = yes[9] != 0
    if a <= 3:
        # Both small ratios have d = a+1. Delay is (b-x) mod d.
        # Delay a denotes a repeat and delay zero costs nothing. Each
        # remaining delay occurs once per d ticks and advances the
        # source by a. Sum the one or two arithmetic progressions.
        stride = a if source else d
        score = 0
        for delay in range(1, a):
            tick = (b-delay) % d
            count = (n+d-1-tick) // d
            # At that tick y = tick + floor((b-tick)/d).
            first = tick + 1 - (source and tick > b)
            score += delay*delay * (count * (2*first + (count-1)*stride) // 2)
        return score

    last = (a*(n-1) + b) // d
    if last <= 7:
        # At most seven divisions. divmod directly gives -t and delay.
        score = yes[0] if b < a else 0
        for j in range(1, last+1):
            neg_tick, delay = divmod(b-d*j, a)
            score += (j+1 if source else 1-neg_tick) * delay*delay
        return score

    # The callback's x is now j and its y is t(j). Transpose the
    # supplied coefficients instead of expanding a new polynomial.
    c = (yes[0], yes[2], yes[1], yes[5], yes[4], yes[3],
         yes[9], yes[8], yes[7], yes[6])
    score = total(last+1, d, a-1-b, a, c)
    if b >= a:
        # Remove the fictitious crossing at j = 0, t = -floor(b/a).
        q, delay = divmod(b, a)
        score -= (1 if source else 1-q) * delay*delay
    return score
