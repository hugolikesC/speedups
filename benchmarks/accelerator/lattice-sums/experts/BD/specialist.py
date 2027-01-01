"""Squared centre errors on a pair of oppositely drifting raster grids.

Let P(x,j) = (c + m*x + 256*j)**2, with c = 128-origin and m = tilt.
Use a primitive K with K(x,0)=0 and K(x,j+1)-K(x,j)=P(x,j).
Before the continuous crossing, export y equals preview z or z+1.
The fee is K(x,y+1)-K(x,z+1), equivalently K(x,y)-K(x,z) after adding
256 to c. After crossing, until the grids separate by a whole row,
the fee is K(x,z)-K(x,y). These identities include negative rows.
Thereafter every column pays P, which takes a single quadratic sum.
"""


def _area(n, a, b, d, c, m, w):
    """Sum 12*K(x,floor((a*x+b)/d)), keeping just the square's three terms.

    The weight (c + m*x + w*j)² stays a square when axes are exchanged.
    For any integer t the signed sum of the squares up to t is given by
    12*K(x,t) = t*(3*(2*c + 2*m*x + w*(t-1))**2 + w*w*(t*t-1)).
    """
    acc = 0
    sign = 1
    while True:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        reverse = 2*a > d
        if reverse:
            u, a, b = u+1, d-a, d-1-b

        # Row = u*x + v +/- f(x), with 0 <= f(x) <= h. Charge the
        # straight edge at f=h by summing powers of x through degree 3.
        h = (a*(n-1)+b)//d
        k = v-h if reverse else v+h
        pairs = n*(n-1) >> 1
        if u:
            squares = pairs*(2*n-1)//3
            wk, wu = w*k, w*u
            g, f = 2*c+wk-w, 2*m+wu
            edge = ((3*g*g + wk*wk - w*w)*(n*k + pairs*u)
                    + (6*g*f + 2*wk*wu)*(pairs*k + squares*u)
                    + (3*f*f + wu*wu)*(squares*k + pairs*pairs*u))
            acc += sign*edge
        elif k:
            g = 2*c+w*(k-1)
            acc += sign*k*(n*(3*g*g+w*w*(k*k-1))
                           + 4*m*pairs*(3*g + m*(2*n-1)))
        if not h:
            return acc

        # Strip j is missing for x < floor((d*j + offset)/a). Its
        # charge is a square in x and j. Summing over x first turns
        # that very square into the next primitive with exchanged axes.
        offset = d-b+a-1
        if reverse:
            c, m, w = c+w*(v-1), -w, m+w*u
        else:
            c, m, w = c+w*v, w, m+w*u
            sign = -sign
        if h <= 2:
            t = offset//a
            g = 2*c+w*(t-1)
            tail = t*(3*g*g+w*w*(t*t-1))
            if h == 2:
                t = (d+offset)//a
                g = 2*(c+m)+w*(t-1)
                tail += t*(3*g*g+w*w*(t*t-1))
            return acc + sign*tail
        # h > 0 implies a > 0. The next divisor is at most d/2.
        n, a, b, d = h, d, offset, a


def _band(n, a, b, p, q, d, c, m):
    """Sum the squares between two decreasing floors at most one row apart.

    Translate the first upper row to zero. Index disputed rows by
    j = -1-i. The upper floor exceeds j on the prefix of length
    floor((d*i + b-a)/(-a)), subject to clipping to [0,n]. The lower
    floor gives the other prefix. Transposing both together cancels
    their common edge before either primitive is evaluated.
    """
    top, b = divmod(b, d)
    q -= top*d
    c += 256*(top-1)
    rows = -((p*(n-1)+q)//d)
    if not rows:
        return 0
    score = (_area(rows, d, b-a, -a, c, -256, m)
             - _area(rows, d, q-p, -p, c, -256, m))//12

    # Only the first lower prefix can be negative, and only the last
    # upper prefix can exceed n. Each line falls more than 1/3 pixel
    # per column, so at most two out-of-window columns need removing.
    if q < p:
        score -= (c-m)**2
        if q < 2*p:
            score -= (c-2*m)**2
    excess = a*n+b+d*(rows-1)
    if excess >= 0:
        edge = c-256*(rows-1)+m*n
        score -= edge*edge
        if excess+a >= 0:
            score -= (edge+m)**2
    return score


def _initial(n, tilt, origin, offset):
    """Before drift reaches one grid unit, sum whole nominal turns."""
    # For positive x the floors equal those with offsets offset-1 and
    # -offset on the 256 grid. A boundary at x=0 needs one extra charge.
    answer = (128+offset)**2 if (origin+offset) % 256 == 0 else 0
    cycles, tail = divmod(n, 256)
    sign = 1
    if tail > 128:
        # Subtract the unused suffix of the final turn.
        cycles += 1
        origin = (origin-tilt*tail) % 256
        tail = 256-tail
        sign = -1
    # Odd tilt visits every residue once. The active values of
    # j = (origin+offset-1-tilt*x) % 256 run from 0 through 2*offset-2.
    # Their errors are symmetric around 128.
    if cycles:
        answer += cycles*(2*offset-1)*(3*128**2+offset*(offset-1))//3
    if not tail:
        return answer
    if tail <= 2:
        j = (origin+offset-1) % 256
        if j < 2*offset-1:
            answer += sign*(127+offset-j)**2
        if tail == 2:
            j = (j-tilt) % 256
            if j < 2*offset-1:
                answer += sign*(127+offset-j)**2
        return answer
    return answer + sign*_band(tail, -tilt, origin+offset-1, -tilt,
                               origin-offset, 256, 384-origin, tilt)


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if not n:
        return 0
    a, b, d = left
    p, q, _ = right
    tilt = yes[4]//512
    c = yes[2]//512
    gap, rate = b-q, p-a
    if (n-1)*rate < d//128:
        return _initial(n, tilt, 128-c, gap//(d//128))

    first = min(n, (gap+rate-1)//rate)
    answer = _band(first, a, b, p, q, d, c+256, tilt)
    if first == n:
        return answer

    # Restart the next band at local x=0 with the preview now higher.
    stop = min(n, (gap+d+rate-1)//rate)
    answer += _band(stop-first, p, p*first+q, a, a*first+b, d,
                    c+tilt*first, tilt)
    if stop == n:
        return answer

    row, export = divmod(a*stop+b, d)
    bias = c+tilt*stop+256*row
    cost = (bias*bias, 2*bias*tilt, 512*bias) + yes[3:]
    return answer + cubic(n-stop, a, export, d, cost)
