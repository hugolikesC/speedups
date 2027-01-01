"""Sum the squared finishing-time differences for the two flag designs.

First charge every plan that fits the fabric and tape. These limits give
a rectangle followed by at most two descending edges. The minimum order
removes a separate triangle. The tape edge has two simple diagonal sums,
so only the cloth edge needs a general floor calculation.
"""


def _triangle(n, start, A, B, D):
    """Six times the cost over x=start+i, y=j, i,j>=0, i+j<n."""
    # Sum i² = n²*(n²-1)/12 and sum i*j = n*(n²-1)*(n-2)/24.
    # Translation adds start*(2*A*i+B*j) + A*start² to each cost.
    top = n*(A+D+B//2)-B
    if not start:
        return n*(n*n-1)//2 * top
    return (n*(n*n-1)//2 * (top + 2*start*(2*A+B))
            + 3*A*start*start*n*(n+1))


def _tape(start, end, stock, A, B, D):
    """Sum along diagonals of constant flag count z=x+y, scaled by six."""
    # The tape limit becomes 15*z <= stock+2*x. Fill to the highest
    # possible z, then remove the missing part of each truncated diagonal.
    top = (stock+2*(end-1))//15
    if end == start+1:
        m = top+1-start
        return m*(6*A*start*start + (m-1)*(3*B*start + D*(2*m-1)))
    first = (stock+2*start)//15 + 1
    score = (_triangle(top+1-start, start, A, B, D)
             - _triangle(top+1-end, end, A, B, D))
    if first > top:
        return score

    # At fixed z, the missing x run from start to ceil((15*z-stock)/2)
    # exclusive. The limit is at most z since 13*z <= stock here.
    # For i=x-start, w=z-start the cost is q*i² + linear*i + constant.
    q = A-B+D
    slope = B-2*D
    change = 6*slope + 30*q
    f2 = 24*D + 15*change
    linear0 = (2*A-B)*start
    square, cross = A*start*start, B*start
    for z in (first, first+1):
        count = (top-z)//2 + 1
        if not count:
            break
        w = z-start
        m = (15*z-stock+1)//2 - start
        linear = linear0 + slope*w
        constant = square + w*(cross + D*w)
        # The sum for i=0..m-1 times six is m times
        # 6*constant + (m-1)*(3*linear+(2*m-1)*q).
        # On diagonal z+2*k, m increases by 15*k. The second factor
        # becomes f0+f1*k+f2*k². Sum the resulting cubic in k directly.
        g = 3*linear + (2*m-1)*q
        f0 = 6*constant + (m-1)*g
        f1 = 12*(cross + 2*D*w) + 15*g + (m-1)*change
        t = count*(count-1)//2
        s = t*(2*count-1)//3
        score -= (f0*(m*count+15*t) + f1*(m*t+15*s) + f2*(m*s+15*t*t))
    return score


def _cloth(start, end, u, v, stock, A, B, D, cubic):
    """Six times the cost below u*x+v*y <= stock for start <= x < end."""
    # For m short-flag choices the scaled sum over 0 <= y < m equals
    # m * [6*A*x² + (m-1)*(3*B*x + D*(2*m-1))].
    # Translate x to start+i so one floor sum suffices for the whole edge.
    n = end-start
    intercept = stock - u*start + v
    if n == 1:
        m = intercept//v
        return m*(6*A*start*start + (m-1)*(3*B*start + D*(2*m-1)))
    weights = (0, 0, D+start*(6*A*start-3*B), 0,
               12*A*start-3*B, 3*(B*start-D), 0, 6*A, 3*B, 2*D)
    return cubic(n, -u, intercept, v, weights)


def solve(width, height, rules, c, cubic, fourth):
    """Use the two stock constraints and the flag count minimum in order."""
    if not width or not height:
        return 0
    (u, v, cloth), (long_tape, _, tape), (_, _, order) = rules
    minimum = -order
    A, B, D = c[3:6]  # A*x² + B*x*y + D*y², B is even
    # The tape lengths are 13k and 15k. Discard any unusable remainder.
    tape //= long_tape//13
    end = min(width, 1+cloth//u, 1+tape//13)
    if width == 1 or height == 1:
        if width == 1:
            end = min(height, 1+cloth//v, 1+tape//15)
            A = D
        if end <= minimum:
            return 0
        return A*(end*(end-1)*(2*end-1) - minimum*(minimum-1)*(2*minimum-1))//6

    # All height choices fit through the last column that can supply
    # height-1 short flags. Use the product of ordinary power sums.
    h = height-1
    full = max(0, min(end, 1+(cloth-v*h)//u, 1+(tape-15*h)//13))
    score = 0
    if full:
        f = full-1
        score = full*height*(A*f*(2*f+1) + 3*(B//2)*f*h + D*h*(2*h+1))

    if full < end:
        # Cloth falls more steeply than tape since u > v. A tie of
        # real heights gives equal floors. Assign it to the cloth edge.
        switch = -((v*tape-15*cloth)//(15*u-13*v))
        split = max(full, min(end, switch))
        if full < split:
            score += _tape(full, split, tape, A, B, D)
        if split < end:
            score += _cloth(split, end, u, v, cloth, A, B, D, cubic)

    # Every below-minimum plan fits both stocks. Let P be the forecast
    # count and L its long part. Then x+y <= .65 P and L >= .45 x.
    # Tape demand is at most 15*.65 P against at least 13 P available.
    # Here u/v <= (18k+63)/(11k+9) <= 1.9 for k >= 16. The cloth slack
    # v*(P-x-y)+(u-v)*(L-x) is at least v*P*(.35-.9*.55*.65) >= 0.
    # Integer requirements still fit after rounding each stock down.
    m = minimum
    if m:
        score -= _triangle(m, 0, A, B, D)
        # m <= .65*.66*(width+height-2), so only one axis can truncate
        # the triangle. Add back that missing tip with its translated cost.
        if m > width:
            score += _triangle(m-width, width, A, B, D)
        elif m > height:
            score += _triangle(m-height, height, D, B, A)
    return score//6
