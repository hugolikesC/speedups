"""Signed cubic mixtures with exact controls for ties and cancellation."""


def _mix(p, q, r):
    xx = ("*", p, ("*", "x", "x"))
    xy = ("*", q, ("*", "x", "y"))
    yy = ("*", r, ("*", "y", "y"))
    return ("*", "y", ("+", ("+", xx, xy), yy))


def _stripes(stop, a, b, d, p, q, r):
    """For the two short periods 3 and 7, sum each residue class exactly.

    On x = i + d*j the rounded value is z + a*j. Expand the bracket
    p*x*x + q*x*y + r*y*y in j, then multiply by z + a*j.
    """
    value = 0
    for i in range(d):
        z = (a*i + b) // d
        length = (stop + d - 1 - i) // d
        linear = length*(length-1)//2
        square = linear*(2*length-1)//3
        base = p*i*i + q*i*z + r*z*z
        slope = 2*p*i*d + q*(i*a + d*z) + 2*r*z*a
        curve = p*d*d + q*d*a + r*a*a
        value += base*(z*length + a*linear)
        value += slope*(z*linear + a*square)
        value += curve*(z*square + a*linear*linear)
    return value


def cases():
    m = 10**15

    # The line is strictly decreasing. The tied position k still receives
    # the positive multiplier. Subtract the whole sum from twice its prefix.
    n, a, b = m, -m, 1-m
    k = n//2 + 1
    threshold = (a*k + b)//3
    coeff = (9999, -10000, -9997)
    sign = ("if", "y", ">=", 0, 1, -threshold, 1, -1)
    falling = ("Signed change at a large negative level", n, a, b, 3,
               ("*", sign, _mix(*coeff)),
               2*_stripes(k+1, a, b, 3, *coeff) - _stripes(n, a, b, 3, *coeff))

    # The last two positions are the only integers between adjacent roots.
    # The cubic factors as y*(3*x - 5*y)*(2*x + 7*y).
    k = m-2
    tied = ("if", "x", "<=", 1, -2*k-1, k*(k+1), _mix(6, 11, -35), 0)
    exact = 0
    for i in (k, k+1):
        height = m*(i+1)
        exact += height*(3*i - 5*height)*(2*i + 7*height)
    adjacent = ("Two neighboring roots at the top of the range", m, m, m, 1, tied, exact)

    # The cubic minus x cubed is (y-x) cubed. It is zero through x=h
    # and -1 afterwards. Both h and h+1 share y=h and the negative weight.
    h = m//2 - 1
    weight = ("if", "y", "==", 1, -2*h, h*h, -9999, 10000)
    residual = ("-", _mix(3, -3, 1), ("*", "x", ("*", "x", "x")))
    cancel = ("A repeated level amid cubic cancellation", m, m-1, h, m,
              ("*", weight, residual), 9999 - 10000*(m-h-2))

    # Strictly inside the band requires 7*(1-radius) <= b-3*x < 7*radius.
    n, b, radius = m-13, m-9, 10**14
    lo = (b - 7*radius)//3 + 1
    hi = (b + 7*radius - 7)//3 + 1
    coeff = (-9997, 6999, -9999)
    band = ("A descending band crossing zero", n, -3, b, 7,
            ("if", "y", "<", 1, 0, -radius*radius, _mix(*coeff), 0),
            _stripes(hi, -3, b, 7, *coeff) - _stripes(lo, -3, b, 7, *coeff))

    # On y=2*x the signed cubic reduces to -2*x cubed. Exclude one root.
    n = 10**12 + 11
    k = n//2
    scale = ("*", 10000, ("*", 10000, 10000))
    heavy = ("*", scale, _mix(9997, -9999, 2500))
    excluded = ("Large scale with one omitted cube", n, 2, 0, 1,
                ("if", "x", "!=", 1, -2*k, k*k, heavy, 0),
                -2*10**12*((n*(n-1)//2)**2 - k**3))

    # Check the short example by direct multiplication of the factors.
    exact = 0
    for i in range(137):
        y = (634-11*i)//9
        exact += abs(y)*(3*i-5*y)*(2*i-7*y)
    positive = ("if", "y", ">", 0, 1, 0, 1, -1)
    small = ("Opposite signs around a short zero crossing", 137, -11, 634, 9,
             ("*", positive, _mix(6, -31, 35)), exact)
    return falling, adjacent, cancel, band, excluded, small
