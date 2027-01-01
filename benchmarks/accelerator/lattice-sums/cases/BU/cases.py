"""Distinct slopes with coprime denominators that first disagree at x=n.

Each pair has identical floors throughout the requested range. Extending
it by just one position would reverse the choice at that final position.
"""


def _tri(k):
    return k*(k+1)//2


def _crossing():
    # The fractions cross within this short run. Their residuals above 3x
    # are x/d and (n-1-x)/r. The second becomes negative just at x=n.
    n = 137
    d = 10**14 + 9
    r = d+1
    penalty = (-1, 0, 0, 0, 0, 0, 0, 0, 0, 0)
    xxy = (0, 0, 0, 0, 0, 0, 0, 1, 0, 0)
    return ("Crossing above the same step", n, (3*d+1, 0, d), "!=",
            (3*r-1, n-1, r), penalty, xxy, 3*_tri(n-1)**2)


def _half(n):
    # For even n >= 8 both real values are t/2 - t/(2*divisor),
    # t=x-1. Odd positive t reaches at most the smaller divisor, and
    # positive even t loses strictly less than one. The floors are
    # -1 once, zero three times, then two of each level up to n/2-2.
    d, r = n-1, n-3
    a, p = d//2, r//2
    cube = (0, 0, 0, 0, 0, 0, 0, 0, 0, 1)
    penalty = (-1, -1, 0, 0, 0, 0, 0, 0, 0, 0)
    return ("Last shared half step", n, (a, -a, d), "==", (p, -p, r),
            cube, penalty, 2*_tri(n//2-2)**2 - 1)


def _descending(width, count):
    # At x=j*width+t, add j to both lines. The resulting numerators
    # count-1-j-count*t and j-count*t are nonnegative for t=0 and
    # strictly between minus their divisor and zero otherwise. Thus
    # y=z=-ceil(x/width) for 0<=j<count. At j=count the first fails.
    n = width*count
    xy = (0, 0, 0, 0, 1, 0, 0, 0, 0, 0)
    penalty = (1, 0, 0, 0, 0, 0, 0, 0, 0, 0)
    # Level -k ends at k*width. Sum x*y over those complete blocks,
    # then remove x=n, where the ideal staircase contributes -n*count.
    squares = count*(count+1)*(2*count+1)//6
    answer = _tri(width-1)*_tri(count) - width**2*squares + n*count
    return ("Descending shared blocks", n, (-count, count-1, n-1), ">=",
            (-count, 0, n+1), xy, penalty, answer)


def _neighbours(pairs):
    # Consecutive Fibonacci ratios. Each double step preserves a*r-p*d=1.
    # Any integer above p*x/r is at least 1/r away. The gap x/(d*r)
    # falls short for x<d, then reaches exactly 1/r with a*x/d integral.
    p, a = 0, 1
    for _ in range(pairs):
        p, a = p+a, p+2*a
    d, r = p+a, a
    penalty = (1, 0, 0, 0, 0, 0, 0, 0, 0, 0)
    cost = (0, 1, -2, 0, 0, 0, 0, 0, 0, 0)
    # The residues of a*x modulo d permute 0 through d-1, so the sum
    # of 2*y is (a-1)*(d-1). Charge x-2*y.
    return ("Adjacent Fibonacci ratios", d, (a, 0, d), ">", (p, 0, r),
            penalty, cost, _tri(d-1) - (a-1)*(d-1))


def cases():
    return (_crossing(), _half(10**15), _descending(2_000_002, 100_000_003),
            _neighbours(34))
