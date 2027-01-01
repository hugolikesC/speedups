"""Bench repair wages and picnic table freight for the park workshop."""

from math import isqrt


def solve_curve(data):
    """Sum the quadratic workload and charge extra only above the allowance."""
    n, (_, regular, overtime) = data
    _, premium, test = overtime
    _, _, a, b, c, excess, _ = test
    allowance = excess[2]

    # Work minus allowance is a*x²+b*x+c, increasing from c < 0.
    # Sum it in sixths of a minute to share one exact division.
    q = 3 * b - a
    all_days = n * (6*c + (n-1)*(q + 2*a*n))
    wages = regular[1] * (all_days + 6*n*allowance)
    if n and (a*(n-1) + b)*(n-1) + c > 0:
        # Equality still earns only the regular wage.
        start = (isqrt(b*b - 4*a*c) - b) // (2*a) + 1
        early = start * (6*c + (start-1)*(q + 2*a*start))
        wages += premium * (all_days - early)
    return wages // 6


def solve_rounded(data):
    """Charge each new trip to the suffix of parks that require it."""
    n, a, b, d, c = data
    trip, fee = c[2], c[4]
    initial, remainder = divmod(b, d)
    # The first load count applies throughout. Work in twice the cost.
    cost = n * (2*(c[0] + initial*trip) + (n-1)*(c[1] + initial*fee))

    # Over d parks the trip count rises by a, with 1 <= a <= 3.
    # The j-th increase recurs at starts s, s+d, s+2d, ...
    for j in range(1, a+1):
        s = (j*d - remainder + a - 1) // a
        if s >= n:
            break
        m = (n-1-s) // d + 1
        # Twice the fare from start r onward is
        # (n-r)*(2*trip + (n+r-1)*fee). Sum this quadratic at r=s+d*i.
        cost += m * (n-s) * (2*trip + (n+s-1)*fee)
        if m > 1:
            t = m * (m-1) // 2
            squares = t * (2*m-1) // 3
            cost -= d * (t * (2*trip + (2*s-1)*fee) + d*fee*squares)
    return cost // 2
