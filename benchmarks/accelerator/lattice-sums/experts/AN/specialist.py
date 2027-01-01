"""Price the two archive formats by counting page allocation thresholds.

Until the byte lengths cross, the current format has a lead of less than
one page. Thus its page count y is either z or z+1. With T(k)=(k³-k)/3,
T(y)-T(z) gives the extra y*(y-1) conversion probes or zero on a tie.
After the crossing the simulator pays only for the current page maps.

The two records have positive widths below a third of a page and both
files start on page one. Thresholds use the supplied offsets, which
already include the adjustment for rounding byte counts upward.
"""


def _missing(n, width, offset, page, maps):
    """Deduct the contributions before each page from 2 to n+1 appears."""
    # For page x+2 the extra charge is (x+1)*(x+2)+maps. It is absent
    # for the first L(x) = ceil((page*(x+2)-offset)/width) snapshots.
    if not n:
        return 0
    bias = 2*page - offset + width - 1
    if n <= 2:
        cost = (maps+2)*(bias//width)
        return cost if n == 1 else cost + (maps+6)*((bias+page)//width)

    # Round the slope to the nearest integer u. The remaining floor
    # starts at zero and increases to h, with sign reversed if reflected.
    u, a = divmod(page, width)
    v, b = divmod(bias, width)
    reflected = a+a > width
    if reflected:
        u, a, b = u+1, width-a, width-1-b
    h = (a*(n-1) + b)//width
    r = v-h if reflected else v+h

    # Replace L(x) by the edge u*x+r. Sum the quadratic times this
    # line in closed form using sums of consecutive rising factorials.
    pair = (n+1)*(n+2)
    edge = n*(4*r*(pair+3*maps) + 3*u*(n-1)*(pair+2*maps))
    if not h:
        return edge//12
    result = 8*edge
    positive = reflected
    n, a, b, d = h, width, width-b+a-1, a

    # Invert the residual floor. The old x becomes a vertical index j,
    # whose weight is (j+1)*(j+2)+maps. Through later inversions retain
    # just one affine form. For cell (x,j) its weight times four is
    # (P*(2*x+1) + Q*(2*j+1) + C)^2 + 4*maps-1.
    P, Q, C = 0, 1, 2
    constant = 12*maps-3
    scaled = 4*constant
    # The initial residual denominator is below 2**19. This loop takes
    # at most 19 reductions regardless of the number of snapshots.
    while n > 1:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        reflected = a+a > d
        if reflected:
            u, a, b = u+1, d-a, d-1-b
        h = (a*(n-1) + b)//d
        r = v-h if reflected else v+h

        # Sum each column up to H=u*x+r. Twelve times its charge is
        # H*(3*(P*(2*x+1)+Q*H+C)^2 + Q^2*(H^2-1) + constant).
        # For H<0 the same polynomial subtracts the cells from H to -1.
        # Center x at (n-1)/2. Odd powers vanish and the mean square
        # of 2*x+1-n is (n^2-1)/3. The expression below scales by 96.
        height = 2*r + u*(n-1)
        mid = 2*(P*n+C) + Q*height
        step = Q*u
        slope = 2*P + step
        edge = n*(height*(3*mid*mid + Q*Q*(height*height-4) + scaled)
                  + (n*n-1)*(height*(slope*slope + step*step) + 2*u*mid*slope))
        result = result + edge if positive else result - edge
        if not h:
            return result//96

        # A residual level z needs correction where x precedes
        # floor((d*z+d-b+a-1)/a). Exchange x and z, substituting
        # j=u*x+v+z to remove excess cells or j=u*x+v-1-z to add
        # reflected ones. The new denominator is at most half the old.
        C += Q*(2*v-u)
        P, Q = (-Q if reflected else Q), P+step
        if not reflected:
            positive = not positive
        n, a, b, d = h, d, d-b+a-1, a
    length = b//d
    mid = P+C+Q*length
    tail = 8*length*(3*mid*mid + Q*Q*(length*length-1) + constant)
    return (result + tail if positive else result - tail)//96


def solve(n, left, rel, right, yes, no, cubic, fourth):
    width, offset, page = left
    other, header, _ = right
    maps = no[2]
    # Even the largest header plus one record fits on the first page.
    if n <= 2:
        return n*maps
    extra = other-width
    stop = (offset-header+extra-1)//extra
    if n > stop:
        # After the crossing only map checks remain. In a page-sized
        # block, odd width visits every byte remainder once. Subtracting
        # their sum from the byte total gives the first block's page sum.
        # Each later block raises every count by width.
        start = offset + width*stop
        blocks, rest = divmod(n-stop, page)
        tail = 0
        if blocks:
            first = start + (width-1)*(page-1)//2
            tail = maps*blocks*(first + width*(page*(blocks-1)//2 + rest))
        if rest:
            tail += cubic(rest, width, start, page, no)
        n = stop
    else:
        tail = 0

    # Price every snapshot at the final levels and correct only the
    # missing pages. The two top cubic values cancel unless y=z+1.
    y = (width*(n-1)+offset)//page
    if y == 1:
        return tail + maps*n
    z = (other*(n-1)+header)//page
    top = n*(maps*y + (y*(y-1) if y != z else 0))
    return (tail + top - _missing(y-1, width, offset, page, maps)
            + _missing(z-1, other, header, page, 0))
