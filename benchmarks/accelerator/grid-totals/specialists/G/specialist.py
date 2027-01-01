"""Score every lit crop origin without enumerating the contact sheet.

The four rules give inclusive intervals for p*x + q*y and p*y - q*x,
in that order, with p and q positive. The only terms in the score are
xx*x² + xy*x*y + yy*y². A column has one rising and one falling limit
on each side. The two intersection positions and the image boundaries
therefore suffice to partition all columns. The four sloping edges need
at most four cubic sums, each with a generated divisor of at most 24.
"""


def _edge(left, stop, a, b, d, A, B, C, cubic):
    """Sum six times the score for row indices less than floor((a*x+b)/d)."""
    n = stop - left
    b += a*left
    # The prefix for rows [0,t) is
    # t * (A*x² + B*x*(t-1) + C*(t-1)*(2*t-1)).
    if n <= 3:
        result = 0
        for x in range(left, stop):
            t = b//d
            result += t*(x*(A*x + B*(t-1)) + C*(t-1)*(2*t-1))
            b += a
        return result
    # Translate x = left + i so a nonzero start still takes just one sum.
    weights = (0, 0, C + left*(A*left-B),
               0, 2*A*left-B, B*left-3*C,
               0, A, B, 2*C)
    return cubic(n, a, b, d, weights)


def solve(width, height, rules, c, cubic, fourth):
    """Return the total squared shift. A quadratic needs only cubic sums."""
    if not width or not height:
        return 0
    p, q, far = rules[0]
    near = -rules[1][2]
    high, low = rules[2][2], -rules[3][2]
    xx, xy, yy = c[3], c[4], c[5]
    if height <= 3 and height < width:
        # Transposition preserves the across coordinate and negates the
        # along coordinate. The short-column formula then covers all rows.
        width, height = height, width
        p, q = q, p
        low, high = -high, -low
        xx, yy = yy, xx
    Y = height-1
    pY, qY = p*Y, q*Y
    D = p*p + q*q
    pn, pf, ql, qh = p*near, p*far, q*low, q*high

    # At fixed x the unrounded lower and upper bounds on y are
    # max(0, (near-p*x)/q, (low+q*x)/p)
    # min(Y, (far-p*x)/q, (high+q*x)/p).
    # Enforce each nonparallel lower/upper pair before rounding. Parallel
    # limits are ordered by construction. A surviving real interval can
    # contain zero rows, in which case its two integer prefixes coincide.
    left = -min(0, (qY-near)//p, high//q, (qh-pn)//D)
    stop = min(width-1, far//p, (pY-low)//q, (pf-ql)//D) + 1
    if left >= stop:
        return 0

    # One to three columns need only the second moment of a row interval.
    if stop-left <= 3:
        score = 0
        for x in range(left, stop):
            lo = -min(0, (p*x-near)//q, (-q*x-low)//p)
            hi = min(Y, (far-p*x)//q, (high+q*x)//p)
            m = hi-lo+1
            score += m*(6*xx*x*x + 3*xy*x*(lo+hi)
                        + yy*(6*lo*hi + (m-1)*(2*m-1)))
        return score//6

    A, B = 6*xx, 3*xy
    # The largest row follows high, possibly the image boundary, then far.
    # Assign a tie of the sloped limits to the first one. The upper prefix
    # includes its boundary row, hence the extra divisor in each intercept.
    switch = (pf-qh)//D + 1
    end = min(stop, switch, (pY-high)//q + 1)
    begin = max(left, switch, (far-qY)//p + 1)
    score = 0
    if end > left:
        score = _edge(left, end, q, high+p, p, A, B, yy, cubic)
    else:
        end = left
    if begin < stop:
        score += _edge(begin, stop, -p, far+q, q, A, B, yy, cubic)
    else:
        begin = stop

    if end < begin:
        # The central rectangle contains all rows. For m consecutive
        # integers starting at l and ending at r, six times their mean
        # square is 6*l*r + (m-1)*(2*m-1). The generated xy is even.
        m = begin-end
        score += m*height*(xx*(6*end*(begin-1) + (m-1)*(2*m-1))
                           + (B//2)*(end+begin-1)*Y + yy*Y*(2*Y+1))

    # Subtract prefixes ending just before the first eligible row. Its
    # ceiling uses divisor minus one. The middle prefix at row zero vanishes.
    switch = (pn-ql)//D + 1
    end = min(stop, switch, (near+p-1)//p)
    if end > left:
        score -= _edge(left, end, -p, near+q-1, q, A, B, yy, cubic)
    begin = max(left, switch, (-low)//q + 1)
    if begin < stop:
        score -= _edge(begin, stop, q, low+p-1, p, A, B, yy, cubic)
    return score//6
