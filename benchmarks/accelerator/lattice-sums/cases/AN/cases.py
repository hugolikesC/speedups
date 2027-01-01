"""Exact x²y charges obtained by splitting the row index as x = 3t+r."""


def _rate(mixed, cube=0):
    """Coefficients of mixed*x²*y + cube*x³."""
    return (0, 0, 0, 0, 0, 0, cube, mixed, 0, 0)


def _first(n):
    return n * (n - 1) // 2


def _second(n):
    return n * (n - 1) * (2*n - 1) // 6


def _lane(n, r, offset=0):
    """Sum (3t+r)²(t+offset) for 0 <= t < n by expanding the product."""
    s = _first(n)
    return (9*s*s + (6*r + 9*offset)*_second(n)
            + (r*r + 6*r*offset)*s + r*r*offset*n)


def _small():
    # y is t-2, t-1, t-1 for r=0,1,2. Only r=1 agrees with z.
    # The last triple lacks r=2. The three sums include the branch signs.
    lane0 = 9 - 81
    lane1 = -1 + 49 + 200
    lane2 = 4 - 64
    return ("Short final triple", 11, (1, -4, 3), "==", (1, -2, 3),
            _rate(1), _rate(-1), lane0 + lane1 + lane2)


def _descending(m):
    # y is -t, -t, -t-1 while z is always -t-1. Before scaling,
    # each triple pays -t*((3t)²+(3t+1)²) + 2*(t+1)*(3t+2)².
    # The cubic terms cancel. At x=3m only the first term remains.
    answer = 500000 * (36*_second(m) + 31*_first(m) + 8*m - 9*m**3)
    return ("Descending cancellation", 3*m + 1, (-1, 1, 3), ">", (-1, -1, 3),
            _rate(500000), _rate(-1000000), answer)


def _rising(m):
    # The right line is x/3 + (x/n - 1/3). In three blocks
    # of 3m rows the gap starts at -1/3, 0, 1/3 respectively.
    # The left floor is t. The right floor differs only at r=0 in
    # block one, where it is t-1, and r=2 in block three, where it is t+1.
    n = 9*m
    answer = _lane(m, 0) + _lane(3*m, 2) - _lane(2*m, 2)
    return ("Two disagreement strips", n, (1, 0, 3), "!=", (3*m + 1, -3*m, n),
            _rate(1), _rate(0), answer)


def _opposed(m):
    # The lines are -x/3 plus and minus e=x/n-1/2. For r=0 the
    # comparison holds through e=0. Before that tie -y=t+1, then
    # at the tie x=9m and -y=3m. The other residues pass for e<1/3,
    # hence t<5m. Both have -y=t+1 except r=2 when e<-1/3 (t<m),
    # where -y=t+2. The endpoints at e=±1/3 have r=0. Every row
    # also contributes x³.
    n = 18*m
    lane0 = _lane(3*m, 0, 1) + (9*m)**2 * (3*m)
    lane1 = _lane(5*m, 1, 1)
    lane2 = _lane(5*m, 2, 1) + 9*_second(m) + 12*_first(m) + 4*m
    answer = _first(n)**2 + lane0 + lane1 + lane2
    return ("Central crossing on a row", n, (1 - 6*m, -9*m, n), "<=", (-1 - 6*m, 9*m, n),
            _rate(-1, 1), _rate(0, 1), answer)


def cases():
    return (_small(), _descending((10**15 - 1) // 3),
            _rising(10**14), _opposed(10**13))
