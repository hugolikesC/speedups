"""Integer grids cut down to descending lines and a narrow strip."""

from math import comb


def _clipped(n):
    # 3x + 5y = 15n + 13 has x = 1+5t, y = 2+3(n-t).
    # The top and right grid edges exclude the first a and last b
    # solutions. Neither grid edge passes through a solution.
    a, b = n//6 + 1, n//7 + 2
    width, height = 5*(n-b) + 5, 3*(n-a) + 4
    k = 10**14
    target = 15*n + 13
    rules = ((-6*k, -10*k, -2*k*target), (3*k, 5*k, k*target))
    c = (29, 0, -17, 13, 0, 0, 0, 2, -5, 0)

    def value(t):
        x, y = 1 + 5*t, 2 + 3*(n-t)
        return x*y*(2*x - 5*y) + 13*x*x - 17*y + 29

    # Newton's forward differences stop at order three. Summing
    # binomial(i,j) over i = 0..count-1 gives binomial(count,j+1).
    r, s, t, u = value(a), value(a+1), value(a+2), value(a+3)
    count = n-b-a+1
    want = (r*count + (s-r)*comb(count, 2) + (t-2*s+r)*comb(count, 3)
            + (u-3*t+3*s-r)*comb(count, 4))
    return "Clipped line with unequal scales", width, height, rules, c, want


def _singleton(p):
    # The two outer normals differ from (p,p+1) by ±(1,1).
    # Their determinants with it have magnitude one. On the equality
    # they require x+y >= total and x+y <= total respectively.
    total = 2*p + 3
    target = p*total + p+1
    rules = ((p+1, p+2, target+total), (-p, -p-1, -target),
             (p-1, p, target-total), (p, p+1, target))
    # Now p*(x+y)+y = target leaves only (p+2,p+1).
    # The individual cubic terms are large, yet (y-x)^3 = -1.
    c = (0, 0, 0, 0, 0, 0, -1, 3, -3, 1)
    side = 2*p + 4
    return "Nearly parallel cuts leave one point", side, side, rules, c, -1


def _gap(p, q):
    # Consecutive Fibonacci numbers p,q are coprime. If px+qy=pq-p-q,
    # then p divides y+1, forcing y >= p-1. Even at x=0 this costs
    # q*(p-1), which exceeds the target by p.
    target = p*q - p - q
    rules = ((p, q, target), (-p, -q, -target))
    return "Long line missing every lattice point", q, p, rules, (1,)*10, 0


def _strip(n):
    # Both walls lie just short of the next integer level. Thus 5x+7y
    # can only be 35n or 35n+1. No integer point touches either wall.
    k, m = 10**14, 10**14 - 1
    rules = ((5*k, 7*k, k*(35*n+2)-1), (-5*m, -7*m, -m*(35*n-1)-1))
    c = (0, 0, 0, 0, 0, 0, 125, -525, 735, -343)
    # Sum (5x-7y)^3. On the first level (7t,5(n-t)), t=0..n,
    # the charges cancel in pairs. On the second level the points are
    # (3+7t,5n-2-5t), t=0..n-1. Their differences 5x-7y are centered
    # at -6 with step 70 and variance 70^2*(n^2-1)/12. The centered
    # cubes cancel, leaving n times (mean^3 + 3*mean*variance).
    want = -n*(216 + 7350*(n*n-1))
    return "Two adjacent descending levels", 7*n+1, 5*n+1, rules, c, want


def cases():
    return (_clipped(10**14 + 7),
            _singleton(5*10**14 - 2),
            _gap(806515533049393, 498454011879264),
            _strip(10**14))
