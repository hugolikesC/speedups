"""Exact squared tracking error for the descending lens carriage."""

from math import gcd


def _squares(n, k, s, d, bias):
    # Sum squares of 2*((s + k*i) % d) + 1 - d + bias.
    # Reflecting the residues negates each term before squaring and
    # keeps the next modulus at most half the current one.
    if 2*k > d:
        k, s, bias = d-k, d-1-s, -bias
    y = 2*s + 1 - d + bias
    if not k or n == 1:
        return n*y*y

    # F(z) = z*(z*z-k*k) gives F(z+2*k)-F(z) = 6*k*(z+k)**2.
    # Telescope from z = y-k and account separately for each wrap.
    wraps, end = divmod(s + k*n, d)
    p = y - k
    q = p + 2*(end-s)
    numerator = (end-s)*(p*p + p*q + q*q - k*k)
    if wraps:
        # After crossing j*d, the overshoot is (s-j*d) % k.
        # Half the missing jump in F is d*(d*d-k*k + 3*u*u),
        # where u is the centered, biased term at that overshoot.
        jumps = _squares(wraps, (-d) % k, (s-d) % k, k, bias)
        numerator += d*(wraps*(d*d-k*k) + 3*jumps)
    return numerator // (3*k)


def solve(n, a, b, d, c):
    # The coefficients expand (d*y - start - a*x)**2 with
    # c[2] = -2*d*start, 0 <= b < d and 0 < -a < d.
    # Error starts at -start and equals top - ((a*x+b) % d).
    if n <= 1:
        return n * c[0]
    error = c[2] // (2*d)
    top = b + error
    k = -a
    total = 0
    if n > 8:
        # Each period visits all residues congruent to b modulo g
        # once, with variance (d*d-g*g)/12 and mean error mean2/2.
        g = gcd(d, k)
        tail = n % (d // g)
        if tail < n:
            mean2 = 2*(top - b % g) - (d-g)
            total = (n-tail)*(3*mean2*mean2 + d*d - g*g) // 12
            if not tail:
                return total
            n = tail
    if n <= 8:
        for _ in range(n):
            total += error*error
            error += k
            if error > top:
                error -= d
        return total

    # Reflect the descending residue so the recurrence advances by k.
    # Its terms are twice the error, hence the factor of four.
    return total + _squares(n, k, d-1-b, d, 2*top+1-d) // 4
