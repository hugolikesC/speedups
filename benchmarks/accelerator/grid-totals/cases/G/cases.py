"""Exact lattice sums near slope one. All breakpoints use integers."""


def _diagonal(n):
    # Each decoy pair says 0 <= d*(y-x)+x <= n-1. They all allow
    # the diagonal and its two neighbours (0,1) and (n-1,n-2).
    # Two exact slope-one edges among the 46 decoys exclude those
    # neighbours and force y=x throughout. Here n must exceed 23.
    edges = []
    for j in range(1, 24):
        d = n - j
        edges.extend(((d-1, -d, 0), (1-d, d, n-1)))
    edges.insert(11, (1, -1, 0))
    edges.insert(36, (-1, 1, 0))

    # 1 + 2xy + xy(x+y) becomes 1 + 2x² + 2x³.
    c = (1, 0, 0, 0, 2, 0, 0, 1, 1, 0)
    squares = n * (n-1) * (2*n-1) // 6
    cubes = (n * (n-1) // 2)**2
    return ("Diagonal among nearly parallel edges", n, n, tuple(edges), c,
            n + 2*squares + 2*cubes)


def _corner(n):
    # For z=y-x-3 the tight pair says 0 <= d*z <= x. With x=0..d
    # only the final column admits z=1. One decoy would let it enter
    # a column early. Another ties the correct bound only at x=d.
    d = n - 1
    rules = ((-d, d-1, 3*(d-1)), (1, -1, -3),
             (-d-2, d+1, 3*(d+1)+1), (-d-1, d, 3*d))
    # z*(x+y)² vanishes along the offset diagonal. The only nonzero
    # cost is at (d,d+4), exactly the upper right corner.
    c = (0, 0, 0, -3, -6, -3, -1, -1, 1, 1)
    return ("One extra corner point", n, n+4, rules, c, (2*d+4)**2)


def _pin(n):
    h = n // 3 + 1
    k = (n-h) // 2
    d = n - 1
    # The sloping bounds on z=y-x-h are (x-k)/d and (x-k)/(d-1).
    # Their slopes differ by 1/(d*(d-1)). To the left of k the bounds
    # reverse. To its right both lie strictly between zero and one.
    # At k they agree at zero, exactly on the slope-one lower edge.
    rules = ((1, -1, -h), (-d, d-1, (d-1)*h-k),
             (-1, 1, h+1), (d+1, -d, k-d*h))
    # Evaluate xy(x+y) + 5x - y + 4 once at (k,k+h).
    c = (4, 5, -1, 0, 0, 0, 0, 1, 1, 0)
    return ("A single integral crossing", n-h, n, rules, c,
            k * (k+h) * (2*k+h) + 4*k - h + 4)


def _neighbours(k, d):
    # With d > k+1, the sloping edges bound y-x below by
    # -1+(x-k)/(d-1) and above by 1+(x-k)/d. Both neighbours
    # survive at k. The square clips a neighbour at either end.
    rules = ((-1, 1, 1), (d, 1-d, d-1+k),
             (-d-1, d, d-k), (1, -1, 1))
    # (x+1)*(y-x)² pays zero on the diagonal and x+1 for each
    # neighbour. Pair x=1..k on the lower side with 2k-x on the
    # upper side. Each of the k pairs contributes 2k+2.
    c = (0, 0, 0, 1, -2, 1, 1, -2, 1, 0)
    return ("Both neighbours at the midpoint", 2*k+1, 2*k+1,
            rules, c, 2*k*(k+1))


def cases():
    n = 10**15
    return _diagonal(n), _corner(n-4), _pin(n), _neighbours(17, n-1)
