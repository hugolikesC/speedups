"""Cue totals by central reflection of the five viewing bands.

Use the shorter stock as x. In coordinates s=x-X, t=y-Y about the two
integer targets, a seat permits |a*s+b*t| <= m. For integer points one
can reason with the unrounded margin since the area is integral. Writing
N,M for the stocks, z=a/b for the seat slope and f for the tolerance,
the upper bound on t is the floor of

    F(z,s) = f*sqrt((N*z)**2 + M**2) - z*s.

The shallowest seat has z<.157. For M>0 and |s|<=N<=M this puts both
t extremes inside (-M/2,M/2), since .33*sqrt(1+.157**2)+.157 < .5.
Thus the long stock never cuts off a valid point. We can pair the
configurations except for at most one column on the short side.
"""


def solve(width, height, rules, c, cubic, fourth):
    """Specialized for the five ordered pairs of opposite area limits."""
    if not width or not height:
        return 0
    # A single setting of either control leaves one centred interval.
    if width == 1 or height == 1:
        if width == 1:
            Y, gain, unit = (height-1)//2, c[8], rules[0][1]
        else:
            Y, gain, unit = (width-1)//2, c[7], rules[0][0]
        k = (rules[0][2]+rules[1][2])//(2*unit)
        return gain*(2*k+1)*(3*Y*(Y+1)+k*(k+1))//3

    # The five slopes are strictly increasing. Reversing their order
    # while exchanging the two colours preserves that property.
    if width <= height:
        N, M, amber, blue = width-1, height-1, c[7], c[8]
        ((a1,b1,h1), (_,_,l1), (a2,b2,h2), (_,_,l2), (a3,b3,h3),
         (_,_,l3), (a4,b4,h4), (_,_,l4), (a5,b5,h5), (_,_,l5)) = rules
    else:
        N, M, amber, blue = height-1, width-1, c[8], c[7]
        ((b5,a5,h5), (_,_,l5), (b4,a4,h4), (_,_,l4), (b3,a3,h3),
         (_,_,l3), (b2,a2,h2), (_,_,l2), (b1,a1,h1), (_,_,l1)) = rules
    X, Y = N//2, M//2
    m1, m5 = (h1+l1)//2, (h5+l5)//2

    # For s>=0 the lower bound always comes from seat 1, as F(z,-s)
    # increases with z. Until s>f*N all seats permit t=0. Thereafter
    # F(z,s) decreases with z, making seat 5 the tightest upper bound.
    # Their intersection limits the projection. Inside the projection,
    # an empty integer section has upper = lower-1, giving zero cost.
    reach = (m5*b1+m1*b5)//(a5*b1-a1*b5)
    L = min(X, reach)
    total = 0
    if N & 1 and reach > X:
        # The unpaired column x=N has s>f*N. Sum the original cost
        # over its y interval using the exclusive primitive, scaled by 6.
        lo = -((l1+a1*N)//b1)
        hi = (h5-a5*N)//b5+1
        z = lo+hi
        total = (N+1)*(hi-lo)*((z+1)*(3*amber*N+2*blue*(z-1))-2*blue*hi*lo)

    # Opposite points cancel every odd term. Their average weight is
    # K+p*s^2+q*s*t+r*t^2, including at the central point.
    base = amber*X+blue*Y
    K = (X+1)*(Y+1)*base
    p, q, r = amber*(Y+1), 2*base+amber+blue, blue*(X+1)

    # With g(z)=F(z,0), g'(z) <= f*z*N^2/M < 1 in the thin case.
    # Then seat 5 bounds s>=1 and seat 1 covers s<=0.
    thin = 3*N*N <= M
    if not thin:
        m2, m3, m4 = (h2+l2)//2, (h3+l3)//2, (h4+l4)//2
    if L <= 5:
        # For a few paired columns sum t and t^2 about each midpoint.
        t = m1//b1
        total += 2*(2*t+1)*(3*K+r*t*(t+1))
        for s in range(1, L+1):
            hi = (m5-a5*s)//b5
            if not thin and 3*s < N:
                hi = min(hi, (m1-a1*s)//b1, (m2-a2*s)//b2,
                         (m3-a3*s)//b3, (m4-a4*s)//b4)
            neg = (m1+a1*s)//b1
            n, mid = hi+neg+1, hi-neg
            total += n*(12*(K+p*s*s)+6*q*s*mid+r*(n*n-1+3*mid*mid))
        return total//6

    if thin:
        edges = ((0,a1,b1,m1), (L,a5,b5,m5))
    else:
        # Adjacent crossings are secant slopes of g, in increasing
        # order even after rounding. Indeed z<8, adjacent z differ
        # by >.3 and each intercept loses less than 2^-21, so each
        # secant shifts by <.000002. Since N<=M and N^2/M>1/3,
        # g'' >= f*N^2/(525*M) > .00017. Adjacent secants were
        # therefore separated by at least .3*.00017 before rounding.
        # The first two b's and last two a's are equal in either view.
        end1 = (m2-m1)//(a2-a1)
        end2 = (m3*b2-m2*b3)//(a3*b2-a2*b3)
        end3 = (m4*b3-m3*b4)//(a4*b3-a3*b4)
        end4 = (m5*b4-m4*b5)//(a5*(b4-b5))
        edges = ((end1,a1,b1,m1), (end2,a2,b2,m2), (end3,a3,b3,m3),
                 (end4,a4,b4,m4), (L,a5,b5,m5))

    # With U(s) the integer upper limit, the lower is -U(-s). The
    # sum over all columns equals the sum of twice the inclusive
    # prefix through U(s), less the value at zero. Polynomial prefixes
    # extend to negative U by subtraction. Handle the t-independent
    # part once, leaving just a cubic in s and U for each edge.
    # With the scale of six, each column's contribution here is
    # 6*(2*U+1)*(K+p*s*s) + 6*q*s*U*(U+1) + 2*r*U*(U+1)*(2*U+1).
    total += 2*(2*L+1)*(3*K+p*L*(L+1))
    A, B, C, D, F = 12*K+2*r, 6*q, 12*p, 6*r, 4*r
    start = -L
    for end, a, b, m in edges:
        if end < start:
            continue
        if end > L:
            end = L
        n = end-start+1
        if n <= 4:
            for s in range(start, end+1):
                t = (m-a*s)//b
                total += t*(A+s*(B+s*C)+t*(D+s*B+t*F))
        else:
            # Translate s to start+x to use one callback per edge.
            weights = (0, 0, A+start*(B+start*C), 0, B+2*start*C,
                       D+start*B, 0, C, B, F)
            total += cubic(n, -a, m-a*start, b, weights)
        start = end+1
    return total//6
