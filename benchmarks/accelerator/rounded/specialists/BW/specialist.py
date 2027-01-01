"""Exact squared feed error for the calibrated tubing cutter."""


def solve(n, a, b, d, c):
    # The cutter advances monotonically with 0 < a < d and -d < b < d.
    # Its nominal position is target + step*x in micrometres.
    if not n:
        return 0
    target = -c[2] // 2000
    step = -c[4] // 2000
    first = -1 if b < 0 else 0
    last = (a*(n-1) + b) // d

    # First score every tick against the last whole millimetre mark.
    offset = target - 1000*last
    s = n*(n-1)//2
    score = n*offset*offset + step*(2*offset*s + step*(s*(2*n-1)//3))
    if first == last:
        return score

    # Mark first+j+1 is absent from a prefix of L ticks. Undoing that
    # millimetre there adds 1000*L*(p*L + 2*q*j + r) to the score.
    p, q, r = step, -1000, 2*(target - 1000*first) - step - 1000
    n, a, b, d = last-first, d, d*(first+1)-b+a-1, a
    correction = 0
    while n > 2:
        # L = m*j + v + floor((a*j+b)/d). Reflect L if that shrinks
        # the remainder, negating the two coefficients linear in L.
        m, a = divmod(a, d)
        v, b = divmod(b, d)
        if 2*a > d:
            m, a, v, b = -m-1, d-a, -v, d-1-b
            q, r = -q, -r

        # Use the highest residual level for every j, then subtract
        # each extra level over its missing prefix in the same form.
        h = (a*(n-1)+b)//d
        top = v + h
        s = n*(n-1)//2
        slope = p*m + q
        correction += ((slope+q)*(m*(s*(2*n-1)//3) + top*s)
                       + (p*top+r)*(m*s + top*n))
        if not h:
            return score + 1000*correction
        p, q, r = -slope, -p, slope - p*(2*v+1) - r
        n, a, b, d = h, d, d-b+a-1, a

    length = b//d
    correction += length*(p*length+r)
    if n == 2:
        length = (a+b)//d
        correction += length*(p*length+2*q+r)
    return score + 1000*correction
