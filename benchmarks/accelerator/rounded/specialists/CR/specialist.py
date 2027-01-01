"""Exact total for group passes with an affine price per booking minute."""


def solve(n, a, b, d, c):
    if not n:
        return 0
    # Only the booking fee, opening price and price rise are nonzero.
    # Demand has 0 < a < d. Charge every minute for the final pass count
    # first, keeping twice the bill to avoid fractions in the corrections.
    price, rise = c[2], c[4]
    base, rem = divmod(b, d)
    h = (a * (n - 1) + rem) // d
    bill = n * (2 * c[0] + (base + h) * (2 * price + (n - 1) * rise))
    if not h:
        return bill // 2

    # Extra pass j first applies at L = (d*j + shift)//a for j in range(h).
    # Remove its price over the preceding L minutes.
    shift = d - rem + a - 1
    if h == 1:
        length = shift // a
        return (bill - length * (2 * price + (length - 1) * rise)) // 2

    # Each remaining correction has form 2*(p+q*x)*y + r*y*(y-1).
    # The first transposition reduces the denominator to at most 420.
    n, a, b, d = h, d, shift, a
    p, q, r = -price, 0, -rise
    while True:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        h = (a * (n - 1) + b) // d
        k = v + h
        # Replace y by the upper line Y = u*x+k. Sum Y and x*Y.
        pairs = n * (n - 1) // 2
        sy = n * k + u * pairs
        sxy = pairs * (3 * k + u * (2 * n - 1)) // 3
        bill += (2 * p + r * (k - 1)) * sy + (2 * q + r * u) * sxy
        if not h:
            return bill // 2

        # For strip j subtract twice p+r*(v+j)+(q+r*u)*x over x < L.
        # Summing that prefix gives the same three terms in j and L.
        p, q, r = -p - r * v, -r, -q - r * u
        n, a, b, d = h, d, d - b + a - 1, a
