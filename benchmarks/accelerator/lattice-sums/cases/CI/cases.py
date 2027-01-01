"""Independent controls where scattered ties change cubic charges."""


def _cube(c, p, q):
    """Coefficients of (c + p*x + q*y) cubed."""
    return (c**3, 3*c*c*p, 3*c*c*q, 3*c*p*p, 6*c*p*q, 3*c*q*q,
            p**3, 3*p*p*q, 3*p*q*q, q**3)


def _triples():
    # y >= z holds only at a tie. The residue x-3*y is 0, 1 or 2,
    # giving successive charges 8, -8 and -1. The final tie adds 8.
    return ("Every third position", 157, (1, 0, 3), ">=", (1, 2, 3),
            _cube(2, 1, -3), _cube(-3, 1, -3), 8 - 52)


def _sparse(n, period):
    # y = -x + floor((x-offset)/period). The other line rounds the
    # fraction up, so equality requires x=offset+k*period. Arrange for
    # the very last position to tie. On those positions x+y=k, even
    # though the expanded cubic has terms as large as x cubed.
    offset = (n-1) % period
    count = (n-1-offset)//period + 1
    left = (1-period, -offset, period)
    right = (1-period, period-1-offset, period)
    # Sum of cubes from 1 through count is the squared triangular number.
    return ("A rare tie on the final row", n, left, "==", right,
            _cube(1, 1, 1), (0,)*10, (count*(count+1)//2)**2)


def _pairs(pairs, rate):
    # For odd rate, y is the ceiling of rate*x/2 and z the floor.
    # At x=2k the tie costs -u³, where u=x+y=(rate+2)k. At x=2k+1
    # the charge is (u+v)³. Cancel the cubes before summing each pair.
    step = rate+2
    v = 1 + (rate+1)//2
    first = pairs*(pairs-1)//2
    second = first*(2*pairs-1)//3
    total = v*(3*step*step*second + 3*step*v*first + pairs*v*v)
    return ("Alternating cubic signs", 2*pairs, (rate, 1, 2),
            ">", (rate, 0, 2), _cube(0, 1, 1), _cube(0, -1, -1), total)


def _cubes(n, start, step):
    """Sum cubes of an arithmetic progression by centering it."""
    # The mean is t/2 and the variance is step²*(n²-1)/12.
    # The odd centered moments vanish by symmetry.
    t = 2*start + (n-1)*step
    return n*t*(t*t + step*step*(n*n-1))//8


def _crossing(width):
    # The second real line differs from the first by (x-4m)/(5m).
    # For x=5k+j, y=-2k+v, and the first line's fractional part is r/5.
    # They tie exactly when (4-r)m <= x < (9-r)m. Thus each residue
    # has its own block of 5*width ties. Outside it z can be below or
    # above y. The last two positions complete only part of a group.
    m = 5*width
    n = 10*m+2
    total = 0
    for j in range(5):
        v, r = divmod(-2*j-1, 5)
        lo = (4-r)*width
        # Start with (x-2y-1)³ everywhere. Replace the tie block by
        # (x+3y+2)³. Inside the cubes the steps in k are 9 and -1.
        base = j-2*v-1
        total += _cubes((n+4-j)//5, base, 9)
        total -= _cubes(m, base+9*lo, 9)
        total += _cubes(m, j+3*v+2-lo, -1)
    return ("Ties before and after crossing", n, (-2, -1, 5), "!=",
            (1-2*m, -5*m, 5*m), _cube(-1, 1, -2), _cube(2, 1, 3), total)


def cases():
    return (_triples(), _sparse(10**15, 10**12-11),
            _pairs(10**14+1, 10**15-1), _crossing(10**13+7))
