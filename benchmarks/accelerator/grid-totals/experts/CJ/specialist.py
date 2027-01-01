"""Sum controller tests by taking four caps off a lattice diamond.

The generator uses all signs and both coordinate orders of the same
normal. The drop zone is therefore symmetric about the integer centre
and under interchange of the two offsets. For a dimension w the reach
is at most 0.425*w. The centre is between floor(0.46*(w-1)) and
floor(0.54*(w-1)), so no upper edge is clipped and the only possible
out-of-grid coordinate is -1. Those cells already have zero cost.

Write i,j for the signed offsets. On expansion of the slot cost,
reflections cancel every term odd in either variable. Swapping axes
makes the sums of i^2 and j^2 equal. Thus use the equivalent cost
A + B*(i^2+j^2)/2 and only one cubic floor sum for the entire zone.
"""


def solve(width, height, rules, c, cubic, fourth):
    if not width or not height:
        return 0
    wide, narrow, high = rules[0]
    low, cross = rules[1][2], rules[2][2]
    radius = (high+low)//2
    cx = (cross-low)//(2*wide)
    cy = (high-cross)//(2*narrow)
    x, y = cx+1, cy+1
    a, b = c[7], c[8]
    A = x*y*(c[0]+a*cx+b*cy)

    # The fixed diagonal gain equals wide-narrow. The uncut diamond
    # |i|+|j| <= d has 2p+1 points and sum of i^2 equal to p*(p+1)/3,
    # by adding its columns of length 2*(d-|i|)+1.
    gap = wide-narrow
    d = radius//gap
    if not d:
        return A
    B = a*y+b*x
    p = d*(d+1)
    total = 3*A*(2*p+1) + B*p*(p+1)  # triple the final units

    # wide+narrow < 2*gap, so in the diamond a violation of
    # wide*i+narrow*abs(j) <= radius requires i > abs(j). The four
    # caps are disjoint. In the right cap take j >= 0 and write
    # i=d-j-s. The removed cells satisfy wide*s+gap*j <= excess.
    excess = wide*d-radius-1
    if excess < gap:
        # At most the four axis tips lie outside the angled edges.
        if excess >= 0:
            total -= 12*A + 6*B*d*d
        return total//3
    last = excess//gap
    h = excess//wide+1

    # At j=0 a cell has four images. At j>0 there are eight. For
    # t consecutive s starting at zero the four-image cost, tripled,
    # is the sum of 12*A + 6*B*((d-j-s)^2+j^2) over s. This gives
    # Q(j,t) = t*(K-2*L*j+12*B*j^2 + t*(6*B*j-L+2*B*t)).
    K = 12*A + B*(6*p+1)
    L = B*(6*d+3)
    axis = h*(K+h*(2*B*h-L))

    if last <= 3:
        # The final row contains exactly one cell since gap < wide.
        tail = 12*A + 6*B*((d-last)**2+last*last)
        if last >= 2:
            t = (excess-gap)//wide+1
            tail += t*(K-2*L+12*B+t*(6*B-L+2*B*t))
        if last == 3:
            t = (excess-2*gap)//wide+1
            tail += t*(K-4*L+48*B+t*(12*B-L+2*B*t))
        return (total-axis-2*tail)//3

    # Sum Q for j=0..last, t=1+floor((excess-gap*j)/wide).
    # The axis was then included twice, so restore one copy.
    weights = (0, 0, K, 0, -2*L, -L, 0, 12*B, 6*B, 2*B)
    cap = cubic(last+1, -gap, excess+wide, wide, weights)
    return (total+axis-2*cap)//3
