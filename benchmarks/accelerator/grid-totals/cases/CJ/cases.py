"""Narrow strips where integer columns select one residue out of three."""


def _squares(n):
    """Sum of y squared for 0 <= y < n."""
    return n*(n-1)*(2*n-1)//6


def _opening(k):
    # z = 3*y-x satisfies 0 <= q*z <= x < 3*q, so z is 0, 1 or 2.
    # Substitution gives 3*y >= (q+1)*z, or y >= k*z. The last y is
    # q-1 for z=0 and q for both other values. At each first point
    # the sloping bound is exact. The weight is (1+z)*y^2.
    q = 3*k-1
    rules = ((1, -3, 0), (-q-1, 3*q, 0))
    c = (0, 0, 0, 0, 0, 1, 0, 0, -1, 3)
    full = _squares(q+1)
    want = _squares(q) + 2*(full-_squares(k)) + 3*(full-_squares(2*k))
    return ("A new residue at each third", 3*q, q+1, rules, c, want)


def _sliver(k):
    # q*z <= x <= (q+1)*z with z = 3*y-x. The slopes differ by
    # 1/(3*q*(q+1)). For z=0..3 write x=q*z+i, 0 <= i <= z.
    # Since q is a multiple of three, i+z must be divisible by three.
    # The last column cuts z=3 down to i=0. Only (z,i) = (0,0),
    # (2,1) and (3,0) survive. Their weights are 1-z^3.
    q = 3*k
    rules = ((-q-1, 3*q, 0), (q+2, -3*(q+1), 0))
    c = (1, 0, 0, 0, 0, 0, 1, -9, 27, -27)
    want = 1 + (1-2**3) + (1-3**3)
    return ("Three points in a narrow wedge", 3*q+1, q+2, rules, c, want)


def _descending(k):
    # Let z = 3*q-x-3*y. The strip is q*z <= x <= (q+1)*z+q-1.
    # Intersecting with the grid leaves z=0,1,2 and x in the respective
    # ranges [0,q-1], [q,2*q], [2*q,3*q-1]. Keep x = -z modulo 3.
    # The shared endpoint 2*q belongs only to z=1. The weight is
    # (x+3*y)^3, constant on each residue line.
    q = 3*k+1
    rules = ((-q-1, -3*q, -3*q*q), (q+2, 3*(q+1), 3*q*(q+1)+q-1))
    c = (0, 0, 0, 0, 0, 0, 1, 9, 27, 27)
    want = (k+1)*((3*q)**3 + (3*q-1)**3) + k*(3*q-2)**3
    return ("Descending strip with a shared endpoint", 3*q, q+1, rules, c, want)


def _diamond(k):
    # z = 3*y-2*x has the same residue as x modulo 3. The two bounds
    # q*abs(z) <= min(x,4*q-x) both change slope at x=2*q.
    q = 3*k+1
    rules = ((-2*q-1, 3*q, 0), (2*q+1, -3*q, 4*q),
             (1-2*q, 3*q, 4*q), (2*q-1, -3*q, 0))
    c = (1, 0, 0, 0, 0, 0, -2, 3, 0, 0)

    # The weight is 1+z*x^2. For z=0 there are 4*k+2 unit weights.
    # Pair z=1 at x=q+3*j with z=-1 at x+1 for j=0..2*k.
    # Each pair contributes 1-2*x and their mean x is q+3*k.
    # At x=2*q, only z=2 of the two extreme values has the right residue.
    want = 4*k+2 + (2*k+1)*(1-2*q-6*k) + 1+8*q*q
    return ("One extra point at the turn", 4*q+1, 8*q//3+1, rules, c, want)


def cases():
    return (
        _opening(10**14+17),
        _sliver(10**15//9-1),
        _descending(10**13+7),
        _diamond(10**15//12-1),
    )
