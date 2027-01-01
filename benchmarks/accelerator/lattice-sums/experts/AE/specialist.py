"""Sum disagreement scores between two descending voltage displays.

Use magnitudes R = -y and I = -z. Before the raw voltages cross, R-I
is zero or one. Twice the charge is R(R+1)-I(I+1). After crossing, until
the raw gap reaches one millivolt, I-R is zero or one and twice the
charge is I(I-1)-R(R-1). Both identities include exact ties.

Consequently a job spanning the crossing needs one long prefix of t(t-1)
and a correction of -2*t² on the initial prefix for each display. Take
the instrument total minus the reference total. Both prefixes of one
display share the same Euclidean reductions. Beyond the second boundary
every sample disagrees and only a linear sum remains.
"""


def _display(rate, offset, unit, base, end, split):
    """Integrate one magnitude, sharing the slope and offset for two endpoints.

    The display reads base + ceil((rate*x-offset)/unit). The first residual
    is zero for either device. At level j above base, the next increment
    is missing on exactly floor((unit*j+offset+rate)/rate) positions.
    """
    n = (rate*(end-1) + unit-1-offset)//unit
    top = base+n
    if split:
        m = (rate*(split-1) + unit-1-offset)//unit
        value = end*top*(top-1) - 2*split*(base+m)**2
        A, delta = -2*base, -1
    else:
        m = 0
        value = end*top*(top+1)
        A, delta = -2*base-2, 0

    # After charging the flat top, subtract the missing increments.
    # The new weight is P(x,t) = t*(A+2*B*x+D*(t-1)) on a floor t.
    # A second prefix, when present, uses A+delta and multiplier -2.
    a, b, d = unit, offset+rate, rate
    B, D = -1, 0
    while n > 1:
        u, rem = divmod(a, d)
        v, phase = divmod(b, d)
        if 2*rem > d:
            # Negate t exactly to halve the next divisor, then use P(x,-t).
            u, rem, v, phase = -u-1, d-rem, -v, d-1-phase
            A, B, delta = 2*D-A, -B, -delta

        # Replace the residual staircase by its highest level h.
        # On this edge t=u*x+r, so only sums of t and x*t are needed.
        h = (rem*(n-1)+phase)//d
        r = v+h
        pairs = n*(n-1)//2
        sx = r*pairs + u*(pairs*(2*n-1)//3)
        value += (A+(r-1)*D)*(r*n+u*pairs)
        if m:
            k = (rem*(m-1)+phase)//d
            s = v+k
            pairs = m*(m-1)//2
            sx -= 2*(s*pairs + u*(pairs*(2*m-1)//3))
            value -= 2*(A+delta+(s-1)*D)*(s*m+u*pairs)
            m = k
        value += (2*B+u*D)*sx
        if not h:
            return value

        # For each missing level j subtract the forward difference
        # A+2*B*x+2*D*(u*x+v+j) over x below the first crossing.
        # This interval has length L = (d*j+d-phase+rem-1)//rem.
        # The new cost is -L*(A+2*D*(v+j)+(B+u*D)*(L-1)).
        A, B, D = -A-2*v*D, -D, -B-u*D
        delta = -delta
        n, a, b, d = h, d, d-phase+rem-1, rem
        if m == n:
            # The endpoints now coincide. Collapse P - 2*(P + delta*t).
            A, B, D = -A-2*delta, -B, -D
            m = 0
    if n:
        t = b//d
        value += t*(A+D*(t-1))
        if m:
            value -= 2*t*(A+delta+D*(t-1))
    return value


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if n < 2:
        return 0
    step, start, unit = left
    drop, probe = -step, -right[0]
    base = (-start)//unit
    bias = right[1]-start
    last = n-1

    # A short sweep can visit just the first few display levels.
    # The reference rises above base+j immediately after j*unit/drop.
    # Count up to four gaps between the respective crossing positions.
    span = drop*last
    if span <= 4*unit:
        stop = bias//probe
        if stop >= last:
            return (base+1)*last
        score = (base+1)*stop
        for j in (1, 2, 3):
            level = j*unit
            if span <= level:
                break
            stop = (level+bias)//probe
            if stop > last:
                stop = last
            score += (base+j+1)*(stop - level//drop)
        return score

    drift = probe-drop
    if last*drift <= bias:
        return (_display(drop, 0, unit, base, n, 0)
                - _display(probe, bias, unit, base, n, 0))//2

    split = bias//drift + 1
    limit = (bias+unit-1)//drift + 1
    end = n if n <= limit else limit
    score = (_display(probe, bias, unit, base, end, split)
             - _display(drop, 0, unit, base, end, split))//2
    if end < n:
        # Use -floor(-w/unit) = floor((w+unit-1)/unit) for the tail.
        intercept = drop*end - start + unit-1
        score += cubic(n-end, drop, intercept, unit, (0, 0, 1, 0, 0, 0, 0, 0, 0, 0))
    return score
