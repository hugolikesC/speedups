"""Sum the survey diagonal by a discrete antiderivative of the cell cost.

For step s in centimetres let g = gcd(s, 100), k = s/g and p = 100/g.
At a stop the reduced coordinate c = floor(b/g) - k*x gives cell c//p.
Put z = 2*c + k + 1 and r = c mod p. The cubic

    F(c) = z**3 + U[r]*z + V[r]

satisfies F(c) - F(c-k) = 6*k*p**2 * (2*(c//p)+1)**2. Thus only
two endpoints are needed for any interval, including negative cells.

For each grid spacing, walk residues in steps of k modulo p. With
h = p-1-2*r we have p*(2*(c//p)+1) = z-k+h. Equate powers of z in
F(c) - F(c-k) = 6*k*(z-k+h)**2 to get, for j = (r-k) mod p,

    U[r] - U[j] = 12*k*h
    V[r] - V[j] = k*(6*h*h - 2*k*k - U[r] - U[j]).

The walk visits every residue since k and p are coprime. Shift U to
mean p*p-1-k*k so the second recurrence closes, then set V[0] = 0.
Each row records g, k, p, the scale and the pairs (U[r], V[r]).
"""

from math import isqrt


_GRID = {
    20: (20, 1, 5, 150, (
        (23, 0), (47, -48), (47, -144), (23, -192),
        (-25, -96),
    )),
    25: (25, 1, 4, 96, (
        (20, 0), (32, -48), (20, -96), (-16, -48),
    )),
    30: (10, 3, 10, 1800, (
        (252, 0), (72, -576), (108, -2304), (360, -1728),
        (108, -1152), (72, -2880), (252, -3456), (-72, -864),
        (-180, -1728), (-72, -2592),
    )),
    35: (5, 7, 20, 16800, (
        (-112, 0), (980, 10416), (1568, -16128), (1652, -57456),
        (1232, -91392), (308, -95760), (-1120, -48384), (308, -1008),
        (1232, -5376), (1652, -39312), (1568, -80640), (980, -107184),
        (-112, -96768), (-1708, -27216), (-448, 2688), (308, -11760),
        (560, -48384), (308, -85008), (-448, -99456), (-1708, -69552),
    )),
    40: (20, 2, 5, 300, (
        (68, 0), (20, -144), (68, -288), (-28, -96),
        (-28, -192),
    )),
    45: (5, 9, 20, 21600, (
        (2100, 0), (2208, -67824), (372, 6048), (912, -47088),
        (-492, -29376), (480, -54000), (-492, -78624), (912, -60912),
        (372, -114048), (2208, -40176), (2100, -108000), (48, 1296),
        (372, -58752), (-1248, -12528), (-492, -50976), (-1680, -54000),
        (-492, -57024), (-1248, -95472), (372, -49248), (48, -109296),
    )),
    50: (50, 1, 2, 24, (
        (8, 0), (-4, 0),
    )),
    55: (5, 11, 20, 26400, (
        (608, 0), (212, -90288), (2192, -25344), (1268, -89232),
        (2720, -101376), (1268, -113520), (2192, -177408), (212, -112464),
        (608, -202752), (-1900, -35376), (-2032, -126720), (212, -11088),
        (-448, -88704), (1268, -62832), (80, -101376), (1268, -139920),
        (-448, -114048), (212, -191664), (-2032, -76032), (-1900, -167376),
    )),
    60: (20, 3, 5, 450, (
        (87, 0), (87, -576), (-57, -144), (15, -288),
        (-57, -432),
    )),
    65: (5, 13, 20, 31200, (
        (4052, 0), (1712, 87984), (308, 33696), (-160, -91728),
        (308, -217152), (1712, -271440), (4052, -183456), (1088, 43056),
        (-940, 79872), (-2032, -1872), (-2188, -131040), (-1408, -236496),
        (308, -247104), (2960, -91728), (308, 63648), (-1408, 53040),
        (-2188, -52416), (-2032, -181584), (-940, -263328), (1088, -226512),
    )),
    70: (10, 7, 10, 4200, (
        (428, 0), (680, -8064), (428, -16128), (-328, -2016),
        (92, -4032), (8, -13440), (-580, -8064), (8, -2688),
        (92, -12096), (-328, -14112),
    )),
    75: (25, 3, 4, 288, (
        (96, 0), (-12, 144), (-48, 0), (-12, -144),
    )),
}


def _f(c, k, p, pairs):
    u, v = pairs[c % p]
    z = 2*c + k + 1
    return z * (z*z + u) + v


def solve(n, a, b, d, expr, total):
    """Use at most six endpoint evaluations for the generated survey."""
    if not n:
        return 0
    _, (_, regular, overlap), extra = expr[1]
    crew = overlap[6]
    if n <= 3:
        # The first five positions are shared and east of the widest strip.
        mid = 2*(b // d) + 1
        squares = mid*mid
        if n >= 2:
            mid = 2*((b + a) // d) + 1
            squares += mid*mid
        if n == 3:
            mid = 2*((b + 2*a) // d) + 1
            squares += mid*mid
        return (regular + crew) * squares

    g, k, p, scale, pairs = _GRID[-a]
    start = b // g
    stop = start - k*n
    first = _f(start, k, p, pairs)
    last = _f(stop, k, p, pairs)
    shared = -overlap[5]
    split = last if n <= shared else _f(start - k*shared, k, p, pairs)
    score = regular * (first - last) + crew * (first - split)

    # At most six cells on either side of the origin are in the strip.
    # The first sampled c strictly below a threshold t is the largest
    # integer <= t-1 congruent to start modulo k.
    if stop < 6*p:
        edge = p * ((isqrt(1 - extra[5]) + 1) // 2)
        enter = edge - 1 - (edge - 1 - start) % k
        if stop < enter:
            leave = -edge - 1 - (-edge - 1 - start) % k
            end = last
            if stop < leave:
                end = _f(leave, k, p, pairs)
                # Woodland starts beyond the strip's western edge.
                wood = extra[7]
                if wood:
                    limit = -p * wood[5] - 1
                    forest = limit - (limit - start) % k
                    if stop < forest:
                        score += wood[6] * (_f(forest, k, p, pairs) - last)
            score += extra[6] * (_f(enter, k, p, pairs) - end)
    return score // scale
