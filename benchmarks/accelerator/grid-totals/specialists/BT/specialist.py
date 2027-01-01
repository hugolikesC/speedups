"""Sum the bridge's squared color imbalance in flag-area coordinates.

With X=B*x and Y=G*y the allowed interval for Y is

    max(0, M-X, (X-p)/L) <= Y <= min(V, C-X, R*X+q).

Here M and C are minimum coverage and budget, V is the gold supply,
L and R are the color ratios, and p and q are the panel allowances.
Each side has two ramps and at most one horizontal piece. Clip in X
before rounding Y. If the real interval contains no multiple of G, its
first allowed and first excluded flag counts are equal.

Let D be the initial imbalance and let z(t)=2*(D+X-G*t)+G. For
F(z)=z³-G²z, F(z(t))-F(z(t+1)) = 24G*(D+X-G*t)². Summing F on the
lower and upper edges therefore accounts for all the rows between them.
"""

from math import gcd


def _edge(lo, end, a, b, d, B, G, D, cubic):
    """Sum F at t=floor((a*x+b)/d) with a local origin at lo."""
    n = end-lo
    b += a*lo
    z = 2*(D+B*lo)+G
    g2 = G*G
    if n <= 2:
        v = z - 2*G*(b//d)
        value = v*(v*v-g2)
        if n == 2:
            v = z + 2*B - 2*G*((a+b)//d)
            value += v*(v*v-g2)
        return value
    common = gcd(a, d)
    period = d//common
    if period == 1:
        step = B-G*(a//d)
        mean = z - 2*G*(b//d) + (n-1)*step
        return n*mean*(mean*mean + step*step*(n*n-1) - g2)

    # Along each residue class z advances by 2*step. Its centered
    # odd moments vanish, and three times its variance over m terms
    # is step²*(m²-1). Use this directly for at most four classes.
    if period <= 4:
        step = B*period-G*(a//common)
        whole, extra = divmod(n, period)
        total = 0
        for j in range(period):
            m = whole + (j < extra)
            mean = z + 2*B*j - 2*G*((b+a*j)//d) + (m-1)*step
            total += m*mean*(mean*mean + step*step*(m*m-1) - g2)
        return total

    # For longer periods remove F at t=0 by a single progression.
    # (F(z)-F(z-2Gt))/(4G) has just six nonzero cubic coefficients.
    mean = z+B*(n-1)
    base = n*mean*(mean*mean+B*B*(n*n-1)-g2)
    weights = (0, 0, (3*z*z-g2)//2, 0, 6*B*z, -3*G*z,
               0, 6*B*B, -6*B*G, 2*g2)
    return base - 4*G*cubic(n, a, b, d, weights)


def solve(width, height, rules, c, cubic, fourth):
    if not width or not height:
        return 0
    (B, G, C), (_, _, neg_min), blue, gold = rules
    M = -neg_min
    L, p = -blue[1]//G, blue[2]
    R, q = -gold[0]//B, gold[2]
    D = c[1]//(2*B)

    # Color exchange negates the imbalance without changing its square.
    # Prefer integral budget slopes and smaller gold denominators.
    if height == 1 or (width != 1 and (B < G or (B == G and L > R))):
        B, G, D = G, B, -D
        L, R, p, q = R, L, q, p
        width, height = height, width
    V = G*(height-1)

    # Compare each lower bound with every upper bound. The two ratio
    # bounds never conflict since L,R >= 2 and both offsets are positive.
    # M <= C holds even for the smallest nonempty flag supply.
    lo = max(0, -((V-M)//B), -((q-M)//((R+1)*B)))
    hi = min(width, 1 + min(C, L*V+p, (L*C+p)//(L+1))//B)
    if lo >= hi:
        return 0
    if hi == lo+1:
        X = B*lo
        first = max(0, -((X-M)//G), -((p-X)//(L*G)))
        end = min(height, 1+min(C-X, R*X+q)//G)
        n = end-first
        twice_mean = 2*(D+X)-G*(first+end-1)
        return n*(3*twice_mean*twice_mean+G*G*(n*n-1))//12

    # Lower ramps meet above zero exactly when M >= p.
    if M >= p:
        fall = rise = min(hi, max(lo, (L*M+p)//((L+1)*B)+1))
    else:
        fall = min(hi, max(lo, (M-1)//B+1))
        rise = min(hi, max(lo, p//B+1))
    total = 0
    if lo < fall:
        total += _edge(lo, fall, -B, M+G-1, G, B, G, D, cubic)
    if fall < rise:
        total += _edge(fall, rise, 0, 0, 1, B, G, D, cubic)
    if rise < hi:
        total += _edge(rise, hi, B, L*G-1-p, L*G, B, G, D, cubic)

    # The two upper ramps meet at gold area (R*C+q)/(R+1).
    # A smaller supply V replaces the peak with a flat section.
    if (R+1)*V >= R*C+q:
        rise = fall = min(hi, max(lo, (C-q)//((R+1)*B)+1))
    else:
        rise = min(hi, max(lo, (V-q)//(R*B)+1))
        fall = min(hi, max(lo, (C-V)//B+1))
    if lo < rise:
        total -= _edge(lo, rise, R*B, q+G, G, B, G, D, cubic)
    if rise < fall:
        total -= _edge(rise, fall, 0, height, 1, B, G, D, cubic)
    if fall < hi:
        total -= _edge(fall, hi, -B, C+G, G, B, G, D, cubic)
    return total//(24*G)
