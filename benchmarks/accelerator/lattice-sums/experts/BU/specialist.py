"""Price the two shortage ramps by prefix sums with shared reductions.

Use missing lots M and Q, the negatives of the two floor balances.
The planned draw eats away its initial lead. Before the crossing,
M-Q is 0 or 1. After the crossing, Q-M is 0 or 1 until the lead
reaches minus one lot. Every later review pays the mismatch rate.

If s is +1 before the crossing and -1 afterwards, then
    2*M*[M != Q] = s*(M² - Q²) + (M-Q)
in the two switching regions. This turns the premium into separate
quadratics, with no sums of mixed projections or fourth powers.
"""


def _ramp(n, draw, stock, lot, linear, square, head=0, earlier=0):
    """Sum linear*M + square*M² and subtract twice the head prefix
    with linear replaced by earlier. Both prefixes use one staircase.
    """
    # Level i+1 first occurs at floor((stock+i*lot)/draw)+1.
    h = (draw*(n-1) + lot-1-stock)//lot
    if h <= 3:
        # A nonempty head ends after at least 97,000 reviews.
        if not h:
            return 0
        last = n-1
        result = (last-stock//draw)*(linear+square)
        if h > 1:
            result += (last-(stock+lot)//draw)*(linear+3*square)
        if h == 3:
            result += (last-(stock+2*lot)//draw)*(linear+5*square)
        return result

    # Charge the top level at every review, then remove each missing
    # increment. The negative increment at i is -linear-(2*i+1)*square.
    value = n*h*(linear+square*h)
    if head:
        k = (draw*(head-1) + lot-1-stock)//lot
        value -= 2*head*k*(earlier+square*k)
        head = k
    n, a, b, d = h, lot, stock+draw, draw
    A, E, B, D = -linear-square, -earlier-square, -square, 0
    if head == n:
        A, B, head = A-2*E, -B, 0
    value *= 6

    # The new summand at x and floor level y is y*(A+2*B*x+D*y).
    # Only the coefficient A differs for the second prefix, where it is E.
    # Each new denominator is at most half the old one.
    while True:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        if 2*a > d:
            # Negate the level exactly and keep a residual slope <= 1/2.
            u, a, v, b = -u-1, d-a, -v, d-1-b
            A, E, B = -A, -E, -B

        # On the upper edge y=u*x+r, the sums of y and x*y are
        # n*t/2 and n*last*(2*t+u-r)/6. Accumulate in sixths.
        last = n-1
        h = (a*last+b)//d
        r = v+h
        j = B+u*D
        mixed = B+j
        t = u*last+2*r
        value += n*(3*(A+r*D)*t + mixed*last*(2*t+u-r))
        if head:
            last = head-1
            k = (a*last+b)//d
            r = v+k
            t = u*last+2*r
            value -= 2*head*(3*(E+r*D)*t + mixed*last*(2*t+u-r))
            head = k
            if h == k:
                # The remaining prefix lengths now agree. Combine weights.
                A, D, j, head = A-2*E, -D, -j, 0
        if not h:
            return value//6

        # The increment from u*x+v+i to the next level is
        # A+(2*v+1)*D + 2*D*i + 2*j*x. Subtracting it for x<L gives
        # L*(new_A - 2*D*i - j*L), with L=ceil(((i+1)*d-b)/a).
        shift = j-(2*v+1)*D
        A, E = shift-A, shift-E
        offset = d-b+a-1
        if h <= 2:
            value //= 6
            m = offset//a
            value += m*(A-j*m)
            if head:  # Only one strip can remain in the shorter prefix.
                value -= 2*m*(E-j*m)
            if h == 2:
                m = (offset+d)//a
                value += m*(A-2*D-j*m)
            return value
        n, a, b, d = h, d, offset, a
        B, D = -D, -j


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if n <= 1:
        return 0
    draw, stock, lot = -left[0], left[1], left[2]
    planned, initial = -right[0], right[1]
    fee, holding, premium = yes[0], -no[2], no[2]-yes[2]
    if n <= 4:
        # Neither projection can need a second lot by the fourth review.
        measured = n-1-stock//draw
        reference = max(0, n-1-initial//planned)
        return measured*holding + (measured-reference)*(fee+premium)

    lead, drift = initial-stock, planned-draw
    if (n-1)*drift <= lead:
        w = 2*fee + premium
        measured = _ramp(n, draw, stock, lot, w+2*holding, premium)
        projected = _ramp(n, planned, initial, lot, w, premium)
        return (measured-projected)//2

    cross = (lead+drift-1)//drift
    limit = (lead+lot+drift-1)//drift
    w = premium-2*fee
    charge = 0
    measured_rate = w+2*holding
    if n > limit:
        # Charge the mismatch rate on measured lots everywhere. Correct
        # that overcharge in the first two regions below.
        # Coprimality makes the remainders a permutation over a period.
        # Use the nearer whole period and add or subtract a short tail.
        cycles, rem = divmod(n, lot)
        offset = lot-1-stock
        if 2*rem > lot:
            cycles += 1
            rem -= lot
        missing = 0
        if cycles:
            period = (draw-1)*(lot-1)//2 + offset
            missing = cycles*(period + draw*(lot*(cycles-1)//2 + rem))
        if rem:
            # For a negative remainder reverse time around the endpoint.
            # -floor((offset-draw*(x+1))/lot) = floor((stock+draw*(x+1))/lot).
            if rem < 0:
                rem, offset = -rem, stock+draw
            missing += cubic(rem, draw, offset, lot, (0, 0, 1, 0, 0, 0, 0, 0, 0, 0))
        charge = (n-limit)*fee + (holding+premium)*missing
        measured_rate -= 2*(holding+premium)
        n = limit

    # Start with the second rule. The correction before cross is twice
    # the difference of 2*fee*M+premium*M² and its counterpart for Q.
    measured = _ramp(n, draw, stock, lot, measured_rate, -premium, cross, -2*fee)
    projected = _ramp(n, planned, initial, lot, w, -premium, cross, -2*fee)
    return charge + (measured-projected)//2
