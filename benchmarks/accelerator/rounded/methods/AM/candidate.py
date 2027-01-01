"""Sum a cubic in x and the signed, rounded quantity y."""

from math import gcd


def _short(n, a, b, d, p, q, r, s, t, u):
    # Only for reduced periods 2 through 5. On x = i + d*j the floor is
    # z + a*j. Expand the factor multiplying y in powers of j, once per i.
    runs, tail = divmod(n, d)
    slope = d*t + u*a
    quadratic = d*d*r + a*slope
    total = 0
    for i in range(d):
        if i == 0 or i == tail:
            count = runs + (i < tail)
            first = count*(count-1)//2
            second = first*(2*count-1)//3
            a1, a2 = a*first, a*second
            a3 = a1*first
        z = (a*i+b)//d
        inner = s + t*i + u*z
        constant = p + i*(q + r*i) + z*inner
        linear = d*(q + 2*r*i) + z*slope + a*inner
        total += constant*(z*count + a1) + linear*(z*first + a2) + quadratic*(z*second + a3)
    return total


def _weighted(n, a, b, d, p, q, r, s, t, u):
    # F(x,y) = y * (p + q*x + r*x*x + y*(s + t*x + u*y)).
    if n == 1:
        y = b//d
        return y*(p + y*(s + u*y))
    if 1 < d <= 5 and n >= d:
        return _short(n, a, b, d, p, q, r, s, t, u)

    if d == 1:
        m, v, h = a, b, 0
    else:
        m, a = divmod(a, d)
        v, b = divmod(b, d)
        if 2*a > d:
            # Negate y exactly, including ties, to halve the next divisor.
            m, a, v, b = -m-1, d-a, -v, d-1-b
            p, q, r, u = -p, -q, -r, -u
        h = (a*(n-1)+b)//d

    # First charge every index at the maximum residual height h.
    k = v + h
    first = n*(n-1)//2
    second = first*(2*n-1)//3
    inner = s + u*k
    slope = t + u*m
    total = ((p + k*inner)*(k*n + m*first)
             + (q + k*slope + m*inner)*(k*first + m*second)
             + (r + m*slope)*(k*second + m*first*first))
    if not h:
        return total

    # Strip j overcharges indices x < L = (d*j+d-b+a-1)//a.
    # Its excess F(x,m*x+v+j+1)-F(x,m*x+v+j) is
    # A + B*x + C*x*x + D*j + E*x*j + 3*u*j*j.
    odd = 2*v + 1
    if not (r or t or u):
        # A quadratic only needs the denominator two for the prefix.
        B = q + 2*m*s
        excess = _weighted(h, d, d-b+a-1, a, 2*(p+odd*s)-B, 4*s, 0, B, 0, 0)
        return total - excess//2
    A = p + odd*s + (3*v*(v+1)+1)*u
    D = 2*s + 3*odd*u
    B = q + odd*t + m*D
    C = r + m*(2*t + 3*m*u)
    E = 2*t + 6*m*u
    # Sum that excess over x first. Scaling by six clears both power
    # sum denominators. The new variables are j and its rounded limit L.
    excess = _weighted(h, d, d-b+a-1, a, 6*A-3*B+C, 6*D-3*E, 18*u,
                       3*(B-C), 3*E, 2*C)
    return total - excess//6


def _floors(n, a, b, d):
    # For a linear y term count cells by reversing the strip order.
    total = 0
    while n:
        m, a = divmod(a, d)
        v, b = divmod(b, d)
        total += m*(n*(n-1)//2) + v*n
        n, b = divmod(a*n + b, d)
        a, d = d, a
    return total


def solve(n, a, b, d, c):
    """Sum the ten supplied monomials, with y rounded toward minus infinity."""
    if n == 0:
        return 0
    base, linear, p, square, q, s, cube, r, t, u = c
    if n == 1:
        y = b//d
        return base + y*(p + y*(s + u*y))
    total = base*n
    if linear or square or cube:
        first = n*(n-1)//2
        total += first*(linear + cube*first) + square*(first*(2*n-1)//3)
    if not (q or r or s or t or u):
        return total + p*_floors(n, a, b, d) if p else total
    if d != 1:
        # Discarding the remainder of b modulo gcd(a,d) preserves the floor.
        g = gcd(a, d)
        if g > 1:
            a, b, d = a//g, b//g, d//g
    return total + _weighted(n, a, b, d, p, q, r, s, t, u)
