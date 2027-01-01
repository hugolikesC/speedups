"""Total squared standing loads across the transfer hall forecasts."""


def solve(n, a, b, d, c):
    # Waiting load is a*x+b with 0 < a < d and 0 <= b < d.
    # The generated cost is (a*x+b - capacity*y)^2.
    if not n:
        return 0
    tri = n * (n - 1) // 2
    unseated = n*c[0] + tri*c[1] + tri*(2*n - 1)//3 * c[3]
    h = (a*(n - 1) + b) // d
    if not h:
        return unseated

    # Factor capacity out of the correction. Initially give all riders'
    # forecasts the maximum bench count h, then undo the missing benches.
    capacity = -c[4] // (2*a)
    correction = n*h * (capacity*h - 2*b - a*(n - 1))

    # Bench t+1 is absent at x < L = ceil((d*(t+1)-b)/a).
    # Its correction over that prefix is L*(A + 2*B*t + C*L).
    A, B, C = 2*b - a - capacity, -capacity, a
    while h > 1:
        n = h
        u, r = divmod(d, a)
        v, s = divmod(d - b + a - 1, a)
        a, b, d = r, s, a
        # L = u*t + v + floor((a*t+b)/d). Each new denominator shrinks.
        h = (a*(n - 1) + b) // d
        w = v + h
        mixed = B + C*u
        tri = n*(n - 1)//2
        correction += n*w*(A + C*w) + tri*(A*u + 2*w*mixed)
        correction += tri*(2*n - 1)//3 * u*(B + mixed)
        # Subtract each excess level by summing its linear increment.
        A, B, C = mixed - A - (2*v + 1)*C, -C, -mixed

    if h:
        # One missing prefix remains, at t = 0.
        length = (d - b + a - 1) // a
        correction += length * (A + C*length)
    return unseated + capacity * correction
