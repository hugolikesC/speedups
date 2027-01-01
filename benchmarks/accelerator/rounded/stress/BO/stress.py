"""Half-unit slopes with alternating exact multiples and halfway remainders."""


def cases():
    # The final sample is 6.5. Flooring gives 0, 2, 3, 5, 6.
    cube = (0, 0, 0, 0, 0, 0, 0, 0, 0, 1)
    last = (5, 15, 5, 10, cube)

    # Negative halves round downward to give -1, -2, -4, -5, -7, -8, -10, -11.
    # The charge x*y*(y-x) mixes two cubic terms.
    mixed = (8, -21, -7, 14, (0, 0, 0, 0, 0, 0, 0, -1, 1, 0))

    # y = floor((x+1)/2). The charge (2*y-x)^3 is zero at every
    # halfway remainder and one at every exact division.
    d = 10**15
    cancel = (d, d//2, d//2, d, (0, 0, 0, 0, 0, 0, -1, 6, -12, 8))

    # With odd slope numerator s, y = floor((1-s*x)/2).
    # At x = 2k and 2k+1, the magnitudes are s*k and s*k+h.
    # Sum the two cubes using sums of k, k^2 and k^3 for 0 <= k < m.
    m = 499999999999999
    s = 333333333333333
    h = (s-1)//2
    tri = m*(m-1)//2
    squares = tri*(2*m-1)//3
    cubes = 2*s**3*tri**2 + 3*s*s*h*squares + 3*s*h*h*tri + m*h**3
    descending = (2*m, -3*s, 3, 6, (0, 0, 0, 0, 0, 0, 0, 0, 0, 1000000))

    return (("last", last, 376),
            ("mixed", mixed, 3348),
            ("cancel", cancel, d//2),
            ("descending", descending, -1000000*cubes))
