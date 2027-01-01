"""Four signed totals for half-tick offsets, including a reversal in phase."""


def _cube(factor, b, u, v):
    """Expand factor * (b + u*x + v*y)^3 in the requested monomial order."""
    return (factor*b**3, 3*factor*b*b*u, 3*factor*b*b*v,
            3*factor*b*u*u, 6*factor*b*u*v, 3*factor*b*v*v,
            factor*u**3, 3*factor*u*u*v, 3*factor*u*v*v, factor*v**3)


def _cubes(k):
    """Sum j^3 for 1 <= j <= k."""
    return (k*(k+1)//2)**2


def _alternating():
    # At x=2i we have y=3i-1 and z=3i. At x=2i+1 both are 3i+1.
    # Thus x+y+2 alternates between 5i+1 and 5i+4. End on an even x.
    score = sum((5*i+1)**3 for i in range(9))
    score -= 2 * sum((5*i+4)**3 for i in range(8))
    return ("Half tick from a negative start", 17, (3, -1, 2), "<", (3, 0, 2),
            _cube(1, 2, 1, 1), _cube(-2, 2, 1, 1), score)


def _cancel(h):
    # z=-x, while y=-x-1 before h and y=-x thereafter. Write K(t)=t^3+t.
    # On the first half charge -15*K(x-y), then K(x-y+1)+1. Both K
    # arguments equal 2x+1, and K(2x+1) = 2*((x+1)^4-x^4).
    # The K totals cancel since (2h)^4 = 16*h^4. Only h ones remain.
    n = 2*h
    yes = (3, 4, -4, 3, -6, 3, 1, -3, 3, -1)
    no = (0, -15, 15, 0, 0, 0, -15, 45, -45, 15)
    return ("Cancellation at the midpoint", n, (1-n, -h, n), "==",
            (1-n, 0, n), yes, no, h)


def _residues(periods):
    # Right is left minus one half, written with a different denominator.
    # r=5-13*x-40*y visits 0..39 once per period. For r<20 add (r+1)^3,
    # otherwise subtract 2*(r-19)^3. The two halves cover the same cubes.
    # The excluded last position has r=(5+13) mod 40, so deduct 19^3.
    score = -periods * _cubes(20) - 19**3
    return ("Descending cycle missing its last tick", 40*periods-1,
            (-13, 5, 40), ">", (-39, -45, 120),
            _cube(1, 6, -13, -40), _cube(-2, -14, -13, -40), score)


def _reverse(h):
    # The unrounded gap falls from +1/2 to -1/2 as 1/2 - x/(4h).
    # The first line has fractional part 3/4 on odd x and 1/4 on even x.
    # Only odd x <= h and even x > 3h disagree. Odd h exercises the
    # inclusive upper crossing at x=h. Each y=floor(x/2) occurs twice
    # except the last, so price all cubes at -2 and reprice those two runs.
    all_cubes = 2*_cubes(2*h) + (2*h+1)**3
    changed = _cubes((h+1)//2) + _cubes(2*h+1) - _cubes(3*h//2+1)
    return ("Half tick ahead to half tick behind", 4*h+1,
            (2, 1, 4), "!=", (2*h-1, 3*h, 4*h),
            _cube(3, 1, 0, 1), _cube(-2, 1, 0, 1), 5*changed - 2*all_cubes)


def cases():
    return (_alternating(), _cancel(10**15//2), _residues(10**15//40),
            _reverse(2**41-1))
