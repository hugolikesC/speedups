"""Four weighted triangles with strict edges encoded by integer limits."""

from math import comb


def _diagonal(n, scale):
    # Exclude x+y=n by one unit in the scaled inequality. The weight
    # x*(x-1)*y marks two ordered choices from x and one from y.
    # For unordered choices use x+y+slack=n-1. Splitting x around
    # two marks and y around one gives six nonnegative parts including
    # slack with sum n-4. Stars and bars gives choose(n+1, 5).
    rules = ((scale, scale, scale*n-1),)
    c = (0, 0, 0, 0, -1, 0, 0, 1, 0, 0)
    return ("Scaled open diagonal", n+1, n+1, rules, c, 2*comb(n+1, 5))


def _reverse(width, height, n, scale):
    # Measure i,j back from the last column and row. Keep i+2*j < 2*n.
    # Both levels 2*k-2 and 2*k-1 have k points for k=1..n, since
    # width >= 2*n and height >= n. The corresponding values of x+2*y
    # are a-2*k and a-2*k-1. Sum the negatives of their squares.
    corner = width-1 + 2*(height-1)
    rules = ((-scale, -2*scale, (2*n-corner)*scale-1),)
    c = (0, 0, 0, -1, -4, -4, 0, 0, 0, 0)
    a = corner+2
    s1 = n*(n+1)//2
    s2 = n*(n+1)*(2*n+1)//6
    want = 4*(2*a-1)*s2 - (2*a*a-2*a+1)*s1 - 8*s1*s1
    return ("Paired levels at the far corner", width, height, rules, c, want)


def _wedge(side, n):
    # Place a tiny triangle between y>x and y<2*(base+n)-x.
    # With x=base+n-k, the difference y-x runs from 1 through 2*k-1.
    # Summing (y-x+1)^3 gives k^2*(2*k+1)^2 - 1 per column. This
    # checks cancellation of large cubic terms even for a small result.
    base = side-2*n-1
    rules = ((-1, 0, -base), (1, -1, -1), (1, 1, 2*(base+n)-1))
    c = (1, -3, 3, 3, -6, 3, -1, 3, -3, 1)
    s2 = n*(n+1)*(2*n+1)//6
    s3 = (n*(n+1)//2)**2
    s4 = s2*(3*n*(n+1)-1)//5
    want = 4*s4 + 4*s3 + s2 - n
    return ("Two open sides near the diagonal", side, side, rules, c, want)


def _reflection(k, g):
    # The intercepts are P and Q. Since 2*p-3*q=1, p and q are
    # coprime. The open edge omits exactly (p*j, q*(g-j)), j=0..g.
    # Reflecting the rectangle through its centre takes t=2*x-3*y
    # to g-t, preserving the weight t*(t-g) on the two strict halves.
    p, q = 3*k+2, 2*k+1
    P, Q = g*p, g*q
    rules = ((q, p, g*p*q-1),)
    c = (0, -2*g, 3*g, 4, -12, 9, 0, 0, 0, 0)

    # On both the rectangle and its diagonal, t has mean g/2, so
    # the mean weight is Var(t)-g^2/4. A uniform index 0..m has
    # variance m*(m+2)/12. The rectangle has independent coordinates,
    # while the omitted points have t increasing by 2*p+3*q per step.
    box12 = (P+1)*(Q+1)*(4*P*(P+2) + 9*Q*(Q+2) - 3*g*g)
    edge12 = (g+1)*((2*p+3*q)**2*g*(g+2) - 3*g*g)
    return ("Unequal intercepts with many boundary ties",
            P+1, Q+1, rules, c, (box12-edge12)//24)


def cases():
    limit = 10**15
    return (
        _diagonal(limit-1, limit),
        _reverse(limit-17, limit-23, 10**14+3, limit//3),
        _wedge(limit, 37),
        _reflection(10**10+3, 32767),
    )
