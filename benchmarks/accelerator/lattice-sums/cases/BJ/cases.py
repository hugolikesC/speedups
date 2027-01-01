"""Strict floor comparisons whose first summand cannot be discarded.

The four first contributions are 1, -17, 1 and 2 respectively. Integer
power sums and a reflection of the selected indices give the totals.
"""

_ZERO = (0,) * 10


def _cube(a, b, c, bonus=0):
    """Coefficients of bonus + (a + b*x + c*y)**3."""
    return (bonus + a**3, 3*a*a*b, 3*a*a*c, 3*a*b*b, 6*a*b*c, 3*a*c*c,
            b**3, 3*b*b*c, 3*b*c*c, c**3)


def _sevenths(n):
    # Subtracting one in the numerator changes the floor just at x=7k.
    # There y=-2k-1. The sum of the first m odd cubes is m^2*(2m^2-1).
    m = (n + 6) // 7
    answer = m*m * (2*m*m - 1) - (n - m)
    return ("Every seventh starting at zero", n, (-2, -1, 7), "<", (-2, 0, 7),
            _cube(0, 0, -1), (-1,) + (0,)*9, answer)


def _single(n):
    # y=-x and z=-x+floor((x-1)/n). Only x=0 passes. At x=1 even
    # the unrounded values tie. The false charge x^3+x*(x+y)^2 is x^3.
    yes = (-17,) + (0,)*9
    no = (0, 0, 0, 0, 0, 0, 2, 2, 1, 0)
    answer = (n * (n-1) // 2)**2 - 17
    return ("One hit before the tie", n, (-n, 0, n), ">", (1-n, -1, n),
            yes, no, answer)


def _drift(m):
    # The second line is -x/37 + (x-stop)/n. Before stop it lies at
    # most 1/37 below the first. A nonintegral first value has fractional
    # part at least 1/37, so only multiples of 37 pass. At and after stop
    # the second line catches up. The hit at zero is included, the one
    # at stop is excluded. The m accepted terms are (1+36*k)^3.
    stop = 37*m
    n = 37*stop
    t = m*(m-1) // 2
    squares = t*(2*m-1) // 3
    answer = m + 3*36*t + 3*36**2*squares + 36**3*t*t
    return ("Descending clocks meet on a multiple", n, (-1, 0, 37), ">",
            (1-stop, -stop, n), _cube(1, 1, 1), _ZERO, answer)


def _reflection(k):
    # 28*a-15*n=1, so a*x visits each residue modulo n once.
    # The strict test holds exactly when a*x=v*n+j for -h<=j<=h.
    # Then y=v-1. Zero is unpaired and contributes 3+(-1)^3=2.
    # The other 2h hits form pairs x,n-x with v values adding to a.
    # Thus 56*v-30*x-1 changes sign within every pair. Its cubes
    # cancel and both bonuses remain. Substitution v=y+1 gives 55.
    n, a = 28*k + 13, 15*k + 7
    h = n // 4
    return ("Unpaired zero among mirrored hits", n, (a, -h-1, n), "<", (a, h, n),
            _cube(55, -30, 56, 3), _ZERO, 6*h + 2)


def cases():
    """Return one short schedule and three large analytical controls."""
    return (_sevenths(99), _single(10**15), _drift(700_000_000_000),
            _reflection(35_000_000_000_000))
