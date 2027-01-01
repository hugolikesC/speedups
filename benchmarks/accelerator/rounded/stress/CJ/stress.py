"""Rounded charges with jumps at or just beyond the two endpoints."""


def cases():
    # The first and last levels each occupy one position.
    # y*(x+2)^2 gives -4, five zeros, the squares 8 through 12, then 338.
    c = (0, 0, 4, 0, 4, 0, 0, 1, 0, 0)
    singletons = ("singletons", (12, 1, -1, 5, c), 844)

    # Jumps at x = 0 and x = 14 bracket the input. Only the first counts.
    # Levels 1 through -4 occur 2, 2, 3, 2, 2, 3 times. Sum y²*(y+1).
    c = (0, 0, 0, 0, 0, 1, 0, 0, 0, 1)
    bracket = ("bracket", (14, -3, 11, 7, c), 4 - 8 - 36 - 144)

    # Cube x+1-97*y. Its first values are 1 and 2, followed by m complete
    # runs from -94 through 2 and only three values of the final run.
    m = 10**13 + 3
    c = (1, 3, -291, 3, -582, 28227, 1, -291, 28227, -912673)
    whole = 9 - (94 * 95 // 2)**2
    amount = 9 + m * whole - 94**3 - 93**3 - 92**3
    residual = ("residual", (97*m + 5, 1, 95, 97, c), amount)

    # In each 2*p+1 positions, y takes the next negative odd value p+1
    # times and the next negative even value p times. Stop on the first
    # position of the next odd level. Sum y³-2*y over each sequence.
    p, m = 40_000_019, 10_000_003
    d = 2*p + 1
    t = m * (m + 1) // 2
    odd = m*m * (3 - 2*m*m)
    even = 4*t - 8*t*t
    last = -(2*m + 1)
    amount = (p+1)*odd + p*even + last**3 - 2*last
    c = (0, 0, -2, 0, 0, 0, 0, 0, 0, 1)
    descending = ("descending", (m*d + 1, -2, -1, d, c), amount)

    return singletons, bracket, residual, descending
