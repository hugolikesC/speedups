"""Checkpoint score by summing the squared error in the cells between guides.

Write E(t) = 256*t + 128 - speed*x. Let J(f,M;Y) be the sum up to Y,
excluding Y, of (x+1)*((256*t+f-speed*x)**2 + M), starting at t=0.
For negative Y use the signed polynomial extension. For each column
before the guides separate by a cell, the two floors coincide or differ
by one. Take sigma from the sign of simulation minus renderer before
rounding, with either sign allowed at equality. One extra view costs

    sigma * (J(f,65536;z) - J(f,65536;y)),  f = 256 - 128*sigma.

This is zero on matches and evaluates E(y)**2 plus the penalty on splits,
weighted by x+1. Setting f=256+delta and M=81920-delta² makes the
summand affine in delta. This allows both orderings in one pass per line.
"""


def _moments(n, speed):
    # Sums of (x+1) times 1, speed*x and (speed*x)**2.
    a = n*(n+1)//2
    b = 2*a*(n-1)*speed//3
    return a, b, b*speed*(3*n-2)//4


def _cap(r, f, penalty, sums):
    # A horizontal edge at Y=r in the original coordinates. Scale by 24.
    s0, s1, s2 = sums
    z = f + 128*(r-1)
    return r*(s0*(24*(z*z+penalty)+131072*(r*r-1)) - 48*z*s1 + 24*s2)


def _edge(n, r, u, B, C, E, F, penalty, t, z, w, j, uu, c3):
    # For Y=u*x+r, center the strip variable around (Y-1)/2. With
    # T+t*x and Z+z*x the doubled factors there, writing T' and Z'
    # for those two lines gives the signed polynomial identity
    # 24 J = Y*(3*T'*(Z'**2+4*penalty)+(Y**2-1)*E*(T'*E+2*B*Z')).
    # Odd centered moments vanish. Sum the cubic inside times Y.
    T, Z = 2*C+B*(r-1), 2*F+E*(r-1)
    p, q = 3*(Z*Z+4*penalty), 6*Z*z
    g = E*(E*T+2*B*Z)
    rr, ru = r*r-1, 2*r*u
    c0, c1 = T*p+rr*g, T*q+t*p+rr*j+ru*g
    c2 = T*w+t*q+ru*j+uu*g
    s1 = n*(n-1)//2
    s2 = s1*(2*n-1)//3
    s3 = s1*s1
    s4 = s2*(6*s1-1)//5
    return (c0*(r*n+u*s1) + c1*(r*s1+u*s2)
            + c2*(r*s2+u*s3) + c3*(r*s3+u*s4))


def _primitive(n, line, speed, delta, sums, cut, early):
    """Sum J(256+delta,81920-delta²) minus twice J(256,81920) before cut.

    Both prefixes share an affine substitution at every reduction. Their
    summands have form (A*x+B*t+C)*((D*x+E*t+F)**2+penalty). Only F
    and the penalty differ. The difference in F stays constant throughout.
    """
    a, b, d = line
    v, b = divmod(b, d)
    # Both rates have magnitude below half a cell per tick. The nearest
    # integer slope is zero. Reflect a negative residual to make it rise.
    flip = a < 0
    if flip:
        a, b = -a, d-1-b
    sign = 1 if flip else -1
    penalty = 81920-delta*delta
    height = (a*(n-1)+b)//d
    result = _cap(v-sign*height, 256+delta, penalty, sums)
    short = 0
    if cut:
        short = (a*(cut-1)+b)//d
        result -= 2*_cap(v-sign*short, 256, 81920, early)

    A, B, C = 0, 1, 1
    D, E, F = -256*sign, -speed, 256*(v+1-flip)+delta
    while height:
        # Level j+1 is missing before x=ceil((d*(j+1)-b)/a).
        # The reflected residual adds these strips, otherwise subtract.
        # Where both prefixes need the same strip, subtracting twice
        # the central square with penalty 81920 mirrors delta and negates.
        if short == height:
            F, sign, short = F-2*delta, -sign, 0
        offset = d-b+a-1
        if height <= 2:
            for j in range(height):
                length = (offset+d*j)//a
                T = 2*(A*j+C)+B*(length-1)
                Z = 2*(D*j+F)+E*(length-1)
                mult = sign
                if j < short:
                    Z, mult = Z-4*delta, -sign
                result += mult*length*(3*T*(Z*Z+4*penalty)
                                       + (length*length-1)*E*(T*E+2*B*Z))
            break

        # The inverse line has at most half the previous denominator.
        n, cut, a, b, d = height, short, d, offset, a
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        flip = 2*a > d
        if flip:
            u, a, b = u+1, d-a, d-1-b
        height = (a*(n-1)+b)//d
        r = v-height if flip else v+height
        # The two caps have the same slopes and leading cubic term.
        t, z = 2*A+B*u, 2*D+E*u
        w, j, uu = 3*z*z, E*(E*t+2*B*z), u*u
        c3 = t*w+uu*j
        result += sign*_edge(n, r, u, B, C, E, F, penalty, t, z, w, j, uu, c3)
        if cut:
            short = (a*(cut-1)+b)//d
            r = v-short if flip else v+short
            result -= 2*sign*_edge(cut, r, u, B, C, E, F-delta, 81920, t, z, w, j, uu, c3)
        if not height:
            break
        # Substitute t=u*x+v+j (reflected t=u*x+v-1-j) in the
        # two factors, then exchange axes so j is the new index.
        if flip:
            v -= 1
            A, B, C = -B, A+u*B, C+v*B
            D, E, F = -E, D+u*E, F+v*E
        else:
            sign = -sign
            A, B, C = B, A+u*B, C+v*B
            D, E, F = E, D+u*E, F+v*E
    return result//24


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if not n:
        return 0
    # The origins straddle zero with identical squared errors in either
    # cell. At x=1 both estimates are in the same cell as the reference.
    if n == 1:
        return yes[0]
    # The xy coefficient is 256² - 512*speed. Each view adds 256² to xy².
    speed = (65536-no[4])//512
    if n == 2:
        return yes[0]+2*(128-abs(speed))**2
    extra = (yes[8] >> 16)-1
    a, b, d = left
    p, q, r = right
    # r=2*d. The gap closes, then grows to a full cell. All ticks
    # starting at stop must disagree, regardless of the fractional phase.
    gap, drift = q-2*b, 2*a-p
    sigma = 1
    if gap < 0:
        gap, drift, sigma = -gap, -drift, -1
    cross = (gap+drift-1)//drift
    stop = (gap+r+drift-1)//drift
    length = min(n, stop)
    cut, early = 0, None
    if length > cross:
        # Use the final order. Undo it before cross by subtracting twice
        # the central primitive, since (U+delta)²+81920-delta² is affine
        # in delta. This correction shares both Euclidean traversals.
        cut, early, sigma = cross, _moments(cross, speed), -sigma

    sums = _moments(length, speed)
    s0, s1, s2 = sums
    if n > stop:
        # Start with every tick split. Subtracting the extra square at
        # y shifts the renderer primitive by one cell in direction sigma.
        value = cubic(n, a, b, d, yes) - extra*(81920*s0-256*s1+s2)
        shift = 128*sigma
    else:
        # Fold the ordinary score into the renderer primitive. Its
        # difference E(t+1)²-E(t)² = 512*(256*t+256-speed*x)
        # telescopes from E(0)², hence the extra shift of 256/extra.
        value = 16384*s0-256*s1+s2
        shift = -sigma*(128+256//extra)
    return value + sigma*extra*(_primitive(length, right, speed, -128*sigma, sums, cut, early)
                                - _primitive(length, left, speed, shift, sums, cut, early))
