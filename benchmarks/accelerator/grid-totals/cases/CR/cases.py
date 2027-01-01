"""Closed forms for thin strips with widely spaced lattice points."""


def _balanced(half, step):
    # The first two bounds put the integer (step-1)*x-step*y strictly
    # between level-1 and level+1, using different scales on each side.
    dx, dy = step, step-1
    a = 4*dx+2
    b = a+half
    level = dy*a-dx*b
    s = 10**15 // step
    t = s-1

    # Consecutive steps are coprime. Every solution is (a,b)+k*(dx,dy).
    # Oblique cuts keep 0 <= k < 2*half, with a tie at each end.
    # The surrounding grid itself admits extra points at both ends.
    last_x = a+(2*half-1)*dx
    last_y = b+(2*half-1)*dy
    rules = ((s*dy, -s*dx, s*level+s-1),
             (-t*dy, t*dx, -t*level+t-1),
             (-1, -1, -a-b),
             (2, 1, 2*last_x+last_y))
    # (x-y)^3 = (k-half)^3. Opposite terms cancel except at -half.
    c = (0, 0, 0, 0, 0, 0, 1, -3, 3, -1)
    return ("Opposite cubes on a rising strip", last_x+dx+2, last_y+dy+2,
            rules, c, -(half**3))


def _taper(n):
    p, q = 31, 47
    width, height = q*n, p*n
    level = p*q*(n+1)-p-q
    # The two edges meet at the last column. For every column the
    # integer excess p*x+q*y-level lies in [0,(width-1-x)/width].
    rules = ((-p, -q, -level),
             (width*p+1, width*q, width*level+width-1))
    # Thus p*(x+1)+q*(y+1)=p*q*(n+1). Coprimality forces
    # x+1=q*i and y+1=p*(n+1-i), where i runs from 1 through n.
    # Summing (x+1)*(y+1)^2 uses sum i*(n+1-i)^2 = n*(n+1)^2*(n+2)/12.
    c = (1, 1, 2, 0, 2, 1, 0, 0, 1, 0)
    want = q*p*p*n*(n+1)**2*(n+2)//12
    return "A descending strip narrows to a point", width, height, rules, c, want


def _alternating(n, q):
    # For odd q, 2*x-q*y in {0,1} selects (q*k,2*k) and
    # (q*k+(q+1)//2,2*k+1). The last odd point lies at x=width.
    width = q*n+(q+1)//2
    rules = ((2, -q, 1), (-2, q, 0))
    # (1-2*(2*x-q*y))*(y+1)^2 gives alternating squares from 1 to
    # (2*n+1)^2. Each pair contributes -4*k-3 before the final square.
    c = (1, -4, 2+2*q, 0, -8, 1+4*q, 0, 0, -4, 2*q)
    return ("Two progressions with alternating signs", width, 2*n+2,
            rules, c, (n+1)*(2*n+1))


def _miss(q):
    # The band 1 <= (q-1)*x-q*y <= 3/2 has positive width. On the
    # lattice the middle expression must be 1, so x+1 is a multiple
    # of q. Its first hit (q-1,q-2) is just outside the half-open grid.
    rules = ((1-q, q, -1), (2*q-2, -2*q, 3))
    c = (1, 0, 0, 1, 1, 0, 0, 0, 0, 1)
    return "The first hit is in the excluded column", q-1, q, rules, c, 0


def cases():
    return (_balanced(400_000_000, 1_000_003),
            _taper(400_000_000_000),
            _alternating(4_000_000_000, 249_999),
            _miss(500_000_000_000_000))
