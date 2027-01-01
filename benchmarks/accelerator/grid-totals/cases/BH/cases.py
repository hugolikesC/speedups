"""Exact totals for steep descending edges near the right side of a grid."""


def _strip(m, q):
    # q is a proper divisor of m. For i=m-1-x the rules give q*y=(m-1)*i+e
    # for e in {0,1}. Since 0 <= i <= q, reducing modulo q gives
    # (i,y) = (0,0), (q,m-1), (1,m/q). The first contributes only 7.
    p = m-1
    rules = ((p, q, p*p+1), (-p, -q, -p*p))
    cost = (7, 0, 0, 0, 0, 0, 0, -1_000_000, 0, 0)
    want = 21 - 1_000_000*((p-q)**2*p + (p-1)**2*(m//q))
    return "Three cells in a narrow strip", m, m, rules, cost, want


def _ramp(w, n, p):
    # At distance 3k+r from the right edge the first allowed y is
    # p*k+ceil(p*r/3). Each residue has n columns, since h=n*p and
    # w >= 3*n. Sum (x+1)*((y+1)^3-y^3) by telescoping vertically.
    h = n*p
    rules = ((-p, -3, -p*(w-1)),)
    cost = (1, 1, 3, 0, 3, 3, 0, 0, 3, 0)
    # s1 through s4 sum k, k^2, k^3 and k^4 over 0 <= k < n.
    s1 = n*(n-1)//2
    s2 = s1*(2*n-1)//3
    s3 = s1*s1
    s4 = s2*(3*n*(n-1)-1)//5
    want = 0
    for r in (0, 1, 2):
        b = (p*r+2)//3
        z = w-r
        # Expand (z-3k)*(h^3-(p*k+b)^3).
        want += ((z*n-3*s1)*(h**3-b**3)
                 - (z*s1-3*s2)*3*p*b*b
                 - (z*s2-3*s3)*3*p*p*b
                 - (z*s3-3*s4)*p**3)
    return "A steep edge with three rounding phases", w, h, rules, cost, want


def _wedge(m, k, b, n):
    # Two slopes differ by 1/(b*d). For i=X-x, j=y-Y, the rules
    # require nonnegative integer slacks l=b*j-a*i and r=c*i-d*j.
    # Since b*c-a*d=1, the inverse is integral and one-to-one,
    # with i=d*l+b*r, j=c*l+a*r.
    d = b-1
    a, c = k*b+1, k*d+1
    X, Y = m-1, m-1-n*a
    rules = ((-a, -b, -a*X-b*Y), (c, d, c*X+d*Y))
    cost = (0, 1, -1, 0, 0, 0, 0, 0, 0, 0)
    # For l+r <= n, i <= n*b and j <= n*a both fit. The next
    # layer has j >= (n+1)*c > n*a
    # because d > n. The triangle has equal sums of l, r and n-l-r.
    count = (n+1)*(n+2)//2
    want = count*(X-Y) - (a+b+c+d)*(n*count//3)
    return "A wedge between nearly parallel edges", m, m, rules, cost, want


def _tip(m, k, length, scale):
    # In local coordinates i=x-center, j=y-center put s=k*i+j.
    # Impose |s+2*t*i| <= length^2+t^2 for 24 distinct t, then
    # tighten just one upper bound by one unit after scaling it.
    center = m-1-(k+length)*length
    cuts = tuple(index*length//11 for index in range(-10, 11))
    cuts += (-length, length-1, length)
    rules = []
    for index, t in enumerate(cuts):
        v = scale-index
        u = v*(k+2*t)
        shift = (u+v)*center
        limit = v*(length*length+t*t)
        loss = 1 if t == length else 0
        rules.append((u, v, shift+limit-loss))
        rules.append((-u, -v, limit-shift))

    # Before tightening, +/-length force |i| <= length and t=0
    # gives |s| <= length^2. The whole figure fits, so inversion
    # about its center cancels (x-y)^3. At i <= length-1 the upper
    # cut at length-1 is tighter than the original last cut by at
    # least one unscaled unit. At i=length only s=0 was allowed,
    # and it satisfied every cut since (length-t)^2 >= 0. Losing
    # that single point leaves the negative of its cost.
    cost = (0, 0, 0, 0, 0, 0, 1, -3, 3, -1)
    want = -((k+1)*length)**3
    return "One missing tip among 48 cuts", m, m, tuple(rules), cost, want


def cases():
    m = 10**15
    return (_strip(m, 10**8),
            _ramp(m, 10**7, 99_999_997),
            _wedge(m, 999_983, 100_003, 9876),
            _tip(m, 100_000_003, 1_000_003, 9_000_000))
