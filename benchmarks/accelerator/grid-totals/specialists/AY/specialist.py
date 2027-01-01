"""Total cue penalties in gap and overlap coordinates.

The four rules are the two inclusive windows on g = y-x and o = 2*x-y.
They give a rectangle of integer pairs since x = g+o and y = 2*g+o.
The score separates into rate * f(g) + layer * o, with
f(g) = g*(g+1)*(2*g+1). The track limits cut at most two ramps out of
the rectangle. All sums below are closed forms, with no floor callbacks.
"""


def _prefix20(t):
    """20 times the sum of F(j) for 0 <= j < t, where F(j) sums f(1..j)."""
    z = t*(t+1)
    return z*(z-2)*(2*t+1)


def solve(width, height, rules, c, cubic, fourth):
    # The smallest legal gap and overlap are both at least one.
    if width < 3 or height < 4:
        return 0
    a, b = -rules[0][2], rules[1][2]
    low, high = -rules[2][2], rules[3][2]
    rate, layer = c[9]//2, c[1]+c[2]

    # Trim ends with no possible partner. For shorter track length S
    # at least 9, a and low are at most S/9, b <= 7*S/16 and high <=
    # 43*S/64. Thus 2*b+low and 2*a+high are already strictly below S.
    if width < 9 or height < 9:
        b = min(b, width-1-low, (height-1-low)//2)
        high = min(high, width-1-a, height-1-2*a)
        if b < a or high < low:
            return 0

    # For gap g, lose max(0, g-u, 2*g-v) overlaps at the top,
    # where u = width-1-high and v = height-1-high. This is the sum
    # of positive parts (g-first) and (g-second). When the width cut
    # is inactive, splitting v into floor and ceiling halves works
    # because g is integral. Otherwise the two cuts meet at v-u.
    v = height-1-high
    first = v//2
    u = width-1-high
    if u < first:
        first = u

    # Twice F(j) is (j+1)^2 * ((j+1)^2 - 1). Taking consecutive
    # differences gives 2*f(j). In a full rectangle the difference
    # F(b)-F(a-1) shares the same factor gaps as the overlap term.
    rows = high-low+1
    gaps = b+1-a
    A, B = a*a, (b+1)*(b+1)
    if first >= b:
        return rows*gaps*(rate*(b+1+a)*(A+B-1) + layer*(low+high))//2

    # Removing g-t copies of f(g) for g>t subtracts (b-t)*F(b)
    # minus the sum of F(j) for t <= j < b, by summation by parts.
    # The first ramp removes the top 1, 2, ..., r overlaps in turn.
    r = b-first
    remaining = rows-r
    edge = _prefix20(b)
    correction = edge-_prefix20(first)
    twice_overlap = rows*gaps*(low+high)
    second = v-first
    if second < b:
        s = b-second
        remaining -= s
        correction += correction if second == first else edge-_prefix20(second)
        # For j = 1..s, remove j consecutive values starting at
        # high-(r-s+j) and descending. Their combined sum over all
        # j is s*(s+1)*(high-r)/2 by the sums of j and j squared.
        twice_overlap -= s*(s+1)*(high-r)

    # The first cut removes j*high - j*(j-1)/2 for j = 1..r.
    # Keep the gap total scaled by 20 and the overlap total by 6.
    gap20 = 10*(remaining*B*(B-1) - rows*A*(A-1)) + correction
    overlap6 = 3*twice_overlap - r*(r+1)*(3*high+1-r)
    return (3*rate*gap20 + 10*layer*overlap6)//60
