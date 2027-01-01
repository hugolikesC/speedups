"""Review costs from two short intervals of possible disagreement.

Before the forecasts cross, the rounded counts differ by at most one.
The same holds after the crossing until they separate by a full pallet.
From then on every manifest needs review. The two short intervals have
opposite signs of disagreement, but neither needs a daily scan.
"""


def _class(n, start, step, phase, setup, label):
    # Days start, start+4, ... have warehouse volume increasing by step.
    count = (n + 3 - start) // 4
    first = (phase + step*start) // 4
    return count*(setup + label*first) + step*label*(count*(count-1)//2)


def _charge(n, a, b, d, C, B, cubic):
    """Sum C*y+B*y², using the near-quarter slope twice."""
    v, rem = divmod(b, d)
    high = 2*a > d
    if high:
        # A three-quarter rate is one pallet per day minus a rising
        # near-quarter floor. Complementing the remainder preserves ties.
        a, rem = d-a, d-1-rem
    h = (a*(n-1) + rem)//d
    if high:
        # Here y = x+v-h is the lower edge. K and F retain the sign
        # so subtracting the strip differences raises it to the data.
        end = v-h
        pairs = n*(n-1)//2
        score = (C+B*end)*(n*end+pairs) + B*(end*pairs + pairs*(2*n-1)//3)
        K, F = 2*B*(1-v)-C, -B
    else:
        end = v+h
        score = n*end*(C+B*end)
        K, F = C+B*(2*v+1), 0
    if not h:
        return score

    # Residual step j+1 begins at L(j) = floor((d*j+d-rem+a-1)/a).
    # Subtracting the excess charge on all earlier days means removing
    # Q(j,L) = K*L + 2*B*j*L + F*L², by the difference of two squares.
    base, phase = divmod(d-rem+a-1, a)
    drift = d-4*a
    sign = 1
    if drift < 0:
        sign, drift, phase = -1, -drift, a-1-phase
    # L(j) = 4*j + base + sign*floor((drift*j+phase)/a).
    steps = (drift*(h-1) + phase)//a
    top = base + sign*steps
    pairs = h*(h-1)//2
    lengths = h*top + 4*pairs
    weighted = top*pairs + 4*(pairs*(2*h-1)//3)
    score -= (K+F*top)*lengths + (2*B+4*F)*weighted
    if not steps:
        return score

    # Restore the omitted differences of Q. Level i starts at width W.
    # Summing Q(j,L+sign)-Q(j,L) over j < W gives
    # linear*W + square*W² + 2*F*i*W. Drift is at most 4156 ticks
    # per four days. At most 680000 days precede the permanent split,
    # so the new problem has at most 283 positions.
    square = sign*(B+4*F)
    linear = sign*(K+2*F*base) + F - square
    shift = a-phase+drift-1
    if steps <= 2:
        width = shift//drift
        score += width*(linear+square*width)
        if steps == 2:
            width = (a+shift)//drift
            score += width*(linear+2*F+square*width)
        return score
    return score + cubic(steps, a, shift, drift,
                         (0, 0, linear, 0, 2*F, square, 0, 0, 0, 0))


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if not n:
        return 0
    a, b, d = left
    p, q, _ = right
    setup, label = yes[0], yes[2]
    if n <= 3:
        y = b//d
        score = 0 if y == q//d else setup + label*y
        if n > 1:
            y = (a+b)//d
            if y != (p+q)//d:
                score += setup + label*y
        if n == 3:
            y = (2*a+b)//d
            if y != (2*p+q)//d:
                score += setup + label*y
        return score

    # If both residual phases stay inside their starting quarter, the
    # floors are exactly (step*x+phase)//4 and (step*x+other)//4.
    # Their initial phases are one or two quarters apart. Only that many
    # residue classes have different forecasts. The odd step is its own
    # inverse modulo four.
    unit = d//4
    step = 3 if 2*a > d else 1
    phase = b//unit
    if (b + (a-step*unit)*(n-1))//unit == phase:
        other = q//unit
        if (q + (p-step*unit)*(n-1))//unit == other:
            gap = phase-other
            target = 0 if gap > 0 else 3
            start = (step*(target-phase)) & 3
            score = _class(n, start, step, phase, setup, label)
            if gap == 2 or gap == -2:
                start = (start + (step if gap > 0 else -step)) & 3
                score += _class(n, start, step, phase, setup, label)
            return score

    # If y-z is zero or s in {-1,1}, twice the cost is
    # (label + 2*s*setup)*(y-z) + s*label*(y²-z²).
    if p > a:
        speed, lead = p-a, b-q
        C, B = 2*setup, label
    else:
        speed, lead = a-p, q-b
        C, B = -2*setup, -label
    cross = (lead+speed-1)//speed
    if n <= cross:
        return (_charge(n, a, b, d, label+C, B, cubic)
                - _charge(n, p, q, d, label+C, B, cubic))//2

    # Combine the two charges at the common endpoint. The terms with
    # opposite signs double and the common label term cancels.
    twice = 2*(_charge(cross, a, b, d, C, B, cubic)
               - _charge(cross, p, q, d, C, B, cubic))
    stop = (lead+d+speed-1)//speed
    warehouse = label-C
    if n > stop:
        # Charge all warehouse labels through n and remove the prefix
        # by adjusting the warehouse coefficient at stop. Each full
        # period has every remainder once because gcd(a,d) = 1.
        if n % d:
            pallets = cubic(n, a, b, d, (0, 0, 1, 0, 0, 0, 0, 0, 0, 0))
        else:
            pallets = n*(2*b + a*(n-1) - (d-1))//(2*d)
        twice += 2*(setup*(n-stop) + label*pallets)
        warehouse -= 2*label
    else:
        stop = n
    twice += _charge(stop, a, b, d, warehouse, -B, cubic)
    twice -= _charge(stop, p, q, d, label-C, -B, cubic)
    return twice//2
