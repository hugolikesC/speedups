"""Count rendered coaster map pixels by pairing opposite camera edges.

Write X,Y for offsets from the reference flag. All six bands are centered.
The upper boundary U(X) determines the lower one by reflection, -U(-X),
before clipping to the grid. Reflecting both coordinates cancels the odd
terms of the cost, reducing the main floor sums from quartic to cubic.
"""


def _paired(start, end, m, h, d, a, b, g, cubic):
    """Six times the sum for positive and reflected strips together."""
    # At offsets X,Y the cost is (a+X)(b+Y)(g+X+Y). Sum both signs
    # from Y=1 to z=floor((m*X+h)/d). Three times this sum is
    # z*(6abg+a+3(a+b+g)X+6bX² + z*(3a+3(a+b+g)X+2az)).
    n = end-start
    k = m*start+h
    e = 3*(a+b+g)
    c = 6*b
    f = 2*a
    A = a*(c*g+1) + start*(e+c*start)
    D = 3*a+e*start
    if n == 1:
        z = k//d
        return 2*z*(A+z*(D+z*f))
    B = e+2*c*start
    if d != 1:
        return 2*cubic(n, m, k, d, (0, 0, A, 0, B, D, 0, c, e, f))

    # Substitute z = k+m*i for X = start+i on the four integral slopes.
    s = n*(n-1)//2
    t = s*(2*n-1)//3
    return 2*((A+k*(D+k*f))*(k*n+m*s)
              + (B+k*e+m*(D+2*k*f))*(k*s+m*t)
              + (c+m*(e+m*f))*(k*t+m*s*s))


def _single(start, end, m, h, d, a, b, g, sign, fourth):
    """Six times a strip when clipping breaks the pairing."""
    # Set X = start+i, z = floor((m*i+k)/d). The sum over Y=1..z
    # including the scale factor is (a+sign*i)*z times
    # (A+B*i+z*(D+3*i+2*z)) after shifting a and g by sign*start.
    n = end-start
    k = m*start+h
    a += sign*start
    g += sign*start
    D = 3*sign*(b+g)+3
    A = 6*b*g+D-2
    B = 6*sign*b+3
    if n == 1:
        z = k//d
        return a*z*(A+z*(D+2*z))
    if d != 1:
        weights = (0, 0, a*A, 0, a*B+sign*A, a*D, 0, sign*B,
                   3*a+sign*D, 2*a, 0, 0, 3*sign, 2*sign, 0)
        return fourth(n, m, k, d, weights)
    s = n*(n-1)//2
    t = s*(2*n-1)//3
    if not m:
        return k*((A+k*(D+2*k))*(a*n+sign*s) + (B+3*k)*(a*s+sign*t))
    u = s*s
    P, Q, R = a*k, a*m+sign*k, sign*m
    return ((A+k*(D+2*k))*(P*n+Q*s+R*t)
            + (B+3*k+m*(D+4*k))*(P*s+Q*t+R*u)
            + m*(3+2*m)*(P*t+Q*u+R*(t*(6*s-1)//5)))


def _cap(y, A, B, C, D, E, F, u, v, stop):
    # Columns where the horizontal grid boundary y is at or below all
    # upper lines. Outside this interval retain the camera envelope.
    i = max((y-D+3)//4, y-C, (y*v-F+u-1)//u)
    j = 1+min((A-y)//4, B-y, E-4*y)
    return (i, j) if i < j else (stop, -stop)


def solve(width, height, rules, c, cubic, fourth):
    if not width or not height:
        return 0
    # The two diagonal projections give cx+cy and cy-cx.
    plus = (rules[2][2]-rules[3][2])//2
    minus = (rules[4][2]-rules[5][2])//2
    x, y = (plus-minus)//2, (plus+minus)//2
    top = height-1-y
    u, v = -rules[10][0], rules[10][1]
    A = rules[0][2]-4*x-y
    B = rules[2][2]-plus
    C = rules[4][2]-minus
    D = rules[6][2]+4*x-y
    E = rules[8][2]-x-4*y
    F = rules[10][2]+u*x-v*y

    # The bands |4X+Y|<=A and |-4X+Y|<=D force |X|<=t.
    # At t the nearest allowed Y to zero has magnitude delta =
    # max(0,4t-min(A,D)). For delta>0, the ratio of the unfloored
    # radii is at most 28/27, so 27(4t+delta)<28(4t-delta+1).
    # Thus delta<=t/6 (zero through t=6). Every camera radius before
    # projection is at least 4t*27/(28*sqrt(17)) > 0.93t for t>0.
    # At |X|<=t the nearest Y allowed by the two steep bands stays
    # within delta. It fits the diagonals since |X|+|Y|<=7t/6, the
    # (1,4) view since |X|+4|Y|<=5t/3, and the last since u/v<0.27.
    # A grid containing the origin permits this nearest Y whenever
    # it permits any Y in the two steep bands at that X.
    t = (A+D)//8
    left = min(x, t, (A+top)//4, (D+y)//4)
    right = min(width-1-x, t, (A+y)//4, (D+top)//4)
    stop = max(left, right)+1

    # One copy of Y=0 per column, plus two signed polynomial prefixes.
    # Even if a column lies on one side of zero, the prefix evaluated
    # at a negative endpoint subtracts exactly the unwanted rows.
    a, b, g = x+c[3], y+c[3], x+y+3
    L, R = left*(left+1), right*(right+1)
    total = b*(6*(left+right+1)*a*g + 3*(a+g)*(R-L)
               + L*(2*left+1)+R*(2*right+1))

    # The (1,4) and (-u,v) lines bound the peak. Most square grids
    # need neither horizontal cut.
    ti, tj = bi, bj = stop, -stop
    peak = (u*E+F)//(4*u+v)
    if top < peak:
        ti, tj = _cap(top, A, B, C, D, E, F, u, v, stop)
        i, j = max(-left, ti), min(right+1, tj)
        if i < j and top:
            total += _single(i, j, 0, top, 1, a, b, g, 1, fourth)
    if y < peak:
        bi, bj = _cap(y, A, B, C, D, E, F, u, v, stop)
        i, j = max(-right, bi), min(left+1, bj)
        if i < j and y:
            total += _single(i, j, 0, y, 1, a, b, g, -1, fourth)

    # Build the single upper envelope in fixed decreasing slope order.
    # A new line starts at the first integer where it wins strictly.
    edges = []
    for m, h, d in ((4, D, 1), (1, C, 1), (u, F, v),
                    (-1, E, 4), (-1, B, 1), (-4, A, 1)):
        while edges:
            start, p, q, r = edges[-1]
            cut = (h*r-q*d)//(p*d-m*r)+1
            if cut > start:
                break
            edges.pop()
        else:
            cut = 1-stop
        if cut < stop:
            edges.append((cut, m, h, d))

    paired = left == right and ti == bi and tj == bj
    end = stop
    if paired and ti == stop and tj == -stop:
        for start, m, h, d in reversed(edges):
            total += _paired(start, end, m, h, d, a, b, g, cubic)
            end = start
        return total//6

    for start, m, h, d in reversed(edges):
        # Rising lines enter a horizontal cut on its left, falling
        # lines leave on its right. Clip the two reflected domains.
        i, j = max(start, -left), min(end, right+1)
        if m > 0:
            j = min(j, ti)
        else:
            i = max(i, tj)
        if paired:
            if i < j:
                total += _paired(i, j, m, h, d, a, b, g, cubic)
        else:
            k, last = max(start, -right), min(end, left+1)
            if m > 0:
                last = min(last, bi)
            else:
                k = max(k, bj)
            # If one endpoint agrees, pair the common part and pay
            # for a quartic on at most one leftover. With both ends
            # different, splitting could add a third floor sum.
            if i == k and i < min(j, last):
                overlap = min(j, last)
                total += _paired(i, overlap, m, h, d, a, b, g, cubic)
                i = k = overlap
            elif j == last and max(i, k) < j:
                overlap = max(i, k)
                total += _paired(overlap, j, m, h, d, a, b, g, cubic)
                j = last = overlap
            if i < j:
                total += _single(i, j, m, h, d, a, b, g, 1, fourth)
            if k < last:
                total += _single(k, last, m, h, d, a, b, g, -1, fourth)
        end = start
    return total//6
