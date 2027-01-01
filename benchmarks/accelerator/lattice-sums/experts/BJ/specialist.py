"""Inspection score for the label scanner and its stretched template.

Measure a cell boundary j by h = 4*j - pitch*x, in quarter cells relative
to the drawing. The strip reaches it when drift*x + offset >= Q*h. Since
the pitch is odd, each h selects one residue of x modulo four. Until the
template leads by a whole cell, a flag means exactly one boundary lies
between the lines. That boundary is y when the strip leads and y+1 when
the template leads. Its inspection weight is (x+1)*(h*h +/- 4*h + 5).

Each complete range of heights uses two quartic sums or at most 16
endpoint pairs. There are at most two such ranges. The final four or
fewer unmatched heights and the uniformly flagged tail are separate.
"""

_Q = 1 << 22


def _complete(lo, hi, u, b, v, q, s, linear, cubic, fourth):
    """Signed contribution where both lines have reached every h in [lo,hi]."""
    # Since s*s = 1 modulo four, x = 4*k - s*h. The first eligible k
    # on the first line is
    # ceil(((Q+s*u)*h-b)/(4*u)). For h>=2 this never gives a negative x.
    # A primitive for x+1 in k is k*(2*k-1-s*h).
    a, p = _Q + s*u, _Q + s*v
    d, r = 4*u, 4*v
    if hi - lo < 16:
        total = 0
        for h in range(lo, hi+1):
            i = (a*h - b + d - 1) // d
            j = (p*h - q + r - 1) // r
            total += (h*(h+linear)+5) * (j-i) * (2*(i+j)-1-s*h)
        return total

    # With t = h-lo the weight factor is t^2+w*t+c. Multiply by the
    # primitive once and use the same polynomial for both endpoints.
    w, c, z = 2*lo + linear, lo*(lo+linear) + 5, -1 - s*lo
    terms = (0, 0, z*c, 0, z*w-s*c, 2*c, 0, z-s*w, 2*w, 0,
             0, -s, 2, 0, 0)
    length = hi - lo + 1
    return (fourth(length, p, p*lo-q+r-1, r, terms, cubic)
            - fourth(length, a, a*lo-b+d-1, d, terms, cubic))


def solve(n, left, rel, right, yes, no, cubic, fourth):
    """Sum the generated != charge. A matching pair contributes zero."""
    if n <= 1:
        return 5*n
    a, b, d = left
    p, q, _ = right
    pitch = -yes[7] // 8
    s = pitch & 3
    stretch = p - a
    u = a - pitch*_Q
    v = u + stretch
    linear = 4
    if u < 0:
        # Both drifts are negative. Complement both integer comparisons
        # and exchange the lines so both increase and the lead is preserved.
        # A boundary h becomes -h, reversing the linear weight and residue.
        u, b, v, q = -v, -q-1, -u, -b-1
        s, linear = 4-s, -4

    # After reflection both lines start above -2Q. With initial gap
    # at least Q, stretch <=88 and u>=381, they cross above 4Q.
    # Hence until the first reaches 2Q, the second cannot reach it.
    # For h=0 the eligible labels are x=4*k with q+4*v*k < 0.
    count = min((n+3) >> 2, (-q-1) // (4*v) + 1)
    total = 5*count*(2*count-1)
    # At h=-1 the residue is s, at h=1 it is 4-s. In either class
    # the first k labels have total traversal length k*(2*k+residue-1).
    if q < -_Q:
        count = min((n+3-s) >> 2, (-_Q-q-s*v-1) // (4*v) + 1)
        total += (6-linear)*count*(2*count+s-1)
    last = b + u*(n-1)
    if last >= _Q:
        i = 0 if b >= _Q else ((_Q-b-1)//u + s) >> 2
        j = min((n+s-1) >> 2, ((_Q-q-1)//v + s) >> 2)
        total += (6+linear)*(j-i)*(2*(i+j)+3-s)
    if last < 2*_Q:
        return total

    # From this cut every label is flagged. Translate the tail to
    # x=0 and remove the nearest integer pitch from the observed slope.
    cut = (d + b - q + stretch - 1) // stretch
    if n > cut:
        y, rem = divmod(a*cut + left[1], d)
        delta = 4*y + 2 - pitch*cut
        step = (pitch+2) // 4
        slope = pitch - 4*step
        m, w = cut + 1, 1 + delta*delta
        # (m+t)*(1+(delta+4*floor((a'*t+rem)/d)-slope*t)^2)
        weights = (m*w, w-2*m*delta*slope, 8*m*delta, m-2*delta*slope,
                   8*(delta-m*slope), 16*m, 1, -8*slope, 16, 0)
        total += cubic(n-cut, a-step*d, rem, d, weights)
        n = cut
        last = b + u*(n-1)

    high = last // _Q
    other = max(1, (q + v*(n-1)) // _Q)
    common = min(high, other)
    if common >= 2:
        # Compare (Q*h-b)/u with (Q*h-q)/v to split the heights by
        # which line reaches them first. Each complete height is used once.
        turn = (b*v - q*u) // (_Q*stretch)
        total += _complete(2, min(common, turn), u, b, v, q, s, linear, cubic, fourth)
        if common > turn:
            total -= _complete(turn+1, common, u, b, v, q, s, -linear, cubic, fourth)

    # At most four heights have only one endpoint before n. Replace
    # their missing endpoint by the first k with 4*k-s*h >= n.
    if other > high:
        high, u, b, linear = other, v, q, -linear
    for h in range(common+1, high+1):
        i = ((_Q+s*u)*h - b + 4*u - 1) // (4*u)
        j = (n + s*h + 3) >> 2
        total += (h*(h+linear)+5) * (j-i) * (2*(i+j)-1-s*h)
    return total
