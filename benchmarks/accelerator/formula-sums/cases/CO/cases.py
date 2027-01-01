"""Compare two integer counter readings at each tick x.

Each counter advances at its own rational rate from a signed starting
phase. Scores use tick indices and whole counter units after rounding
toward negative infinity. The six comparisons cover all six operators.
"""


def _tri(n):
    return n*(n+1)//2


def _squares(n):
    return n*(n+1)*(2*n+1)//6


def _examples(d, k, r, u, h, m):
    # After subtracting x, the two readings are floor((x-a)/d) and
    # floor((b-x)/(d+1)). Since b-a = k < d, both are zero throughout
    # [a,b]. Outside that window one is negative and the other nonnegative.
    a, b = d*k, (d+1)*k
    shared = (
        "Squared readings during a long tie",
        "sum(((rise*x - lag)//span)**2 for x in range(n) "
        "if (rise*x - lag)//span == (span*x + lead)//rise)",
        dict(n=2*a, rise=d+1, span=d, lag=a, lead=b),
        _squares(b)-_squares(a-1),
    )

    # Now the right phase ends one tick before a. The counters jump past
    # each other without a tie. For x<a the lag behind x takes each value
    # from 1 through k exactly d times. The other ticks cost one point.
    jump = (
        "A crossing without equality",
        "sum((((rise*x - lag)//span) - x)**2 "
        "if (rise*x - lag)//span < (span*x + lead)//rise else 1 "
        "for x in range(n))",
        dict(n=2*a+1, rise=d+1, span=d, lag=a, lead=a-1),
        d*_squares(k)+a+1,
    )

    # Perturb x/2 in opposite directions by less than half a unit.
    # At x=2j+1 both readings equal j. The only even tie is x=2r.
    # On the other even ticks the scores 2j+1 sum to (2r)^2-(2r+1).
    p, q = 3*r+1, 3*r+2
    alternating = (
        "One extra tie on the even ticks",
        "sum(x + 1 if (fast*x - phase)//period != (slow*x + phase)//cycle "
        "else ((fast*x - phase)//period)**3 for x in range(n))",
        dict(n=4*r, fast=p+1, slow=q-1, phase=2*r, period=2*p, cycle=2*q),
        (2*r)**2-(2*r+1)+_tri(2*r-1)**2+r**3,
    )

    # With a reference rate of -1/3 the offsets from -x/3 are
    # (x-3r)/(3p) and (3r-x)/(3q). Only multiples of three can differ.
    # The left wins at x=3j with r<j<2r, where it reads -j.
    p, q = 4*r+1, 4*r+2
    falling = (
        "Negative readings past the exact tie",
        "sum((x + 1) * ((rate*x - phase)//period) for x in range(n) "
        "if (rate*x - phase)//period > (other*x + phase)//cycle)",
        dict(n=6*r, rate=1-p, other=-1-q, phase=3*r, period=3*p, cycle=3*q),
        -3*(_squares(2*r-1)-_squares(r))-_tri(2*r-1)+_tri(r),
    )

    # Both real counters reach h at tick pivot. All earlier ticks pass,
    # with u copies of each reading 0 through h-1. After the pivot the
    # faster counter may only tie. For left reading h+j the tie lasts
    # u-j ticks, from offset j*(u+1) through (j+1)*u-1, for 0<=j<u.
    # Summing j*(u-j) gives u*(u²-1)/6. Here h>=u covers all ties.
    pivot = u*h
    staircase = (
        "Shrinking runs of equal readings",
        "sum(x//period for x in range(n) if x//period <= (x + advance)//cycle)",
        dict(n=2*pivot, period=u, advance=h, cycle=u+1),
        u*_tri(h-1)+h*_tri(u)+u*(u*u-1)//6,
    )

    # The two rates differ by 1/(m*(m-1)). Subtract x from each
    # reading. The left drops from -1 to -2 just after tick m-lag.
    # The right drops from 0 to -1 at that tick. Only that tick passes.
    lag = m//2+1
    tick = m-lag
    singleton = (
        "One tie between nearly parallel lines",
        "sum(x * ((left*x - lag)//period)**2 for x in range(n) "
        "if (left*x - lag)//period >= (right*x + lead)//cycle)",
        dict(n=m, left=m-1, right=m-2, lag=lag, lead=tick-1,
             period=m, cycle=m-1),
        tick*(tick-1)**2,
    )
    return shared, jump, alternating, falling, staircase, singleton


def cases():
    return _examples(31_000_019, 13_000_007, 40_000_000_000_009,
                     10_003, 40_000_001_117, 10**15)
