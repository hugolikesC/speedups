"""Integrate the tilted photograph using only its upper boundary.

Use doubled coordinates i=2*x-X and j=2*y-Y, with X=width-1, Y=height-1.
The four supplied bounds are symmetric about the sheet center, including
the rounding of half-pixel edges. Reflect x for a negative tilt. The two
photo constraints are then |R*i+S*j|<=U and |-S*i+R*j|<=V, with positive
R and S and R^2+S^2=65^2. The sheet and the photograph both admit the
half-turn (i,j) -> (-i,-j). Pairing their costs cancels all odd terms.
"""


def solve(width, height, rules, c, cubic, fourth):
    """Sum registration error in at most two cubic floor sums."""
    if not width or not height:
        return 0

    R, rise, umax = rules[0]
    S = abs(rise)
    U = umax + rules[1][2]
    V = rules[2][2] + rules[3][2]
    X, Y = width - 1, height - 1

    # Intersect the three allowed intervals for j. Pairwise overlap
    # suffices on a line. Each pair gives one bound on |i|. Retain only
    # columns of the sheet's parity, a symmetric consecutive interval.
    extent = min(X, (U + S*Y) // R, (V + R*Y) // S, (R*U + S*V) // 4225)
    count = width - 2*((width - extent) // 2)
    if not count:
        return 0
    a = count - 1  # i runs from -a to a in steps of two.

    # K is the square of twice the error at the original sheet center.
    # The error is bias+sx*x+sy*y, so c[5]=sy^2>0 and c[4]=2*sx*sy.
    # After reflection the mixed coefficient is always nonpositive.
    xx, xy, yy = c[3], c[4], c[5]
    K = (c[2] + (xy // 2)*X + yy*Y)**2 // yy

    # For a column whose largest row allowed by the upper bounds is j,
    # place its upper boundary at M=j+1. The polynomial
    #   G(i,M) = M * (A + B*i^2 + C*i*M + D*M^2)
    # has G(i,j+1)-G(i,j-1) equal to 48 times the paired average cost
    # (K + xx*i^2 - |xy|*i*j + yy*j^2)/4. The lower boundary in column
    # i is -M(-i), and G(i,-m)=-G(-i,m). Thus summing just the upper
    # G and dividing by 24 counts all rows. A real interval containing
    # no grid row has equal lower and upper boundaries and contributes zero.
    A, B, C, D = 6*K - 2*yy, 6*xx, -3*abs(xy), 2*yy

    # Write M=2*h+odd. From the left the rising photo edge gives
    # h=floor((S*t+v)/R). From the right the other edge gives
    # h=floor((R*t+u)/S). Take their minimum with the sheet cap.
    cap, odd = divmod(height, 2)
    parity = 1 - odd
    v = (V - S*a + R*parity) // 2
    u = (U - R*a + S*parity) // 2
    if not a:
        M = 2*min(cap, v // R, u // S) + odd
        return M * (A + D*M*M) // 24

    # Compare real edges before rounding. Assign a tie to the left
    # and let the horizontal cap take all ties with the sheet.
    split = (R*(R*a + u) - S*v) // 4225 + 1
    left = max(0, min(count, split, (R*cap - v + S - 1) // S))
    right = max(0, min(count, count - split, (S*cap - u + R - 1) // R))
    middle = count - left - right
    score = 0
    if middle:
        # On the horizontal section, mean(i)=left-right and the mean
        # squared deviation is (middle^2-1)/3. B is a multiple of six.
        mean = left - right
        score = middle*height * (A + B*mean*mean + (B//3)*(middle*middle - 1)
                                 + height*(C*mean + D*height))

    # Both side intervals start at local t=0. Reversing the right interval
    # negates i, changing only the mixed coefficient. Expand G directly.
    base, slope, square = A + B*a*a, -4*B*a, 4*B
    for n, step, offset, divisor, cross in ((left, S, v, R, C), (right, R, u, S, -C)):
        if not n:
            continue
        j, k = -cross*a, 2*cross
        if n == 1:
            M = 2*(offset // divisor) + odd
            score += M * (base + M*(j + D*M))
            continue
        if n <= 4:
            for t in range(n):
                M = 2*((offset + step*t) // divisor) + odd
                score += M * (base + t*(slope + square*t) + M*(j + k*t + D*M))
            continue
        # A nearly integral slope can round to a straight line on a
        # short edge. An integral secant proves this, since the rounding
        # error from it stays in [0,1) by linearity. Among these four
        # tilts the smallest distance to an integer slope is 1/16.
        if n <= 16:
            lo = offset // divisor
            hi = (offset + step*(n-1)) // divisor
            rate, rem = divmod(hi - lo, n-1)
            if not rem:
                # Use i=mean+t and M=mid+rate*t with centered t of
                # mean square (n*n-1)/3. Only constant and even terms survive.
                mean, mid = n-1-a, lo+hi+odd
                center = mid*(A + B*mean*mean + mid*(cross*mean + D*mid))
                second = (B*(mid + 2*mean*rate)
                          + rate*(cross*(2*mid + mean*rate) + 3*D*mid*rate))
                score += n*center + n*(n*n-1)//3 * second
                continue
        if odd:
            weights = (base + j + D, slope + k, 2*base + 4*j + 6*D,
                       square, 2*slope + 4*k, 4*j + 12*D,
                       0, 2*square, 4*k, 8*D)
        else:
            weights = (0, 0, 2*base, 0, 2*slope, 4*j, 0, 2*square, 4*k, 8*D)
        score += cubic(n, step, offset, divisor, weights)
    return score // 24
