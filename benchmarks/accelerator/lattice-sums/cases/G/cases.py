"""Four pairs of identical real schedules expressed in different units.

The three integers in each line are scaled by the same positive factor.
Both floors must agree at every position, including negative boundaries.
Each unused arm has the opposite sign from the expected nonzero charges.
"""


def _sevenths():
    # Both lines represent (-5*x-1)/7. The square of 1+5*x+7*y is
    # the squared remainder. Each seven positions permute 0 through 6.
    square = (1, 10, 14, 25, 70, 49, 0, 0, 0, 0)
    penalty = (-1, 0, 0, 0, 0, 0, 0, 0, 0, 0)
    return ("Negative sevenths", 21, (-10, -2, 14), "==", (-15, -3, 21),
            square, penalty, 3 * (6 * 7 * 13 // 6))


def _nearly_one(d):
    # The common real value is x+(1-x)/d. For d>1, x-y is zero at
    # x=0,1, then one for d positions, two for d and three for d-1.
    # The expanded cube cancels terms of order x^3 at each position.
    cube = (0, 0, 0, 0, 0, 0, 1, -3, 3, -1)
    penalty = (-1, -1, 0, 0, 0, 0, 0, 0, 0, 0)
    answer = d + 8*d + 27*(d-1)
    return ("Almost unit slope", 3*d+1, (2*d-2, 2, 2*d), "!=",
            (3*d-3, 3, 3*d), penalty, cube, answer)


def _descending(n, step):
    # Scaling by three and five preserves -step*(x+1)+1/2, whose
    # floor is -step*(x+1). The sum of the first n cubes is triangular
    # number n squared. Truncating toward zero would change every term.
    a = -2*step
    charge = (0, 0, 0, 0, 0, 0, 0, 0, 0, 10**6)
    penalty = (1, 0, 0, 1, 0, 0, 0, 0, 0, 0)
    answer = -10**6 * step**3 * (n*(n+1)//2)**2
    return ("Descending half units", n, (3*a, 3*(a+1), 6), "<",
            (5*a, 5*(a+1), 10), penalty, charge, answer)


def _staircase(width, radius):
    # For each level j from -radius through radius, the positions are
    # x = width*(radius+j) + t with 0 <= t < width. In sum(x*y^2)
    # the cubic term in j vanishes by symmetry, leaving a square sum.
    origin = width*radius
    n = width*(2*radius+1)
    charge = (0, 0, 0, 0, 0, 0, 0, 0, 1, 0)
    penalty = (-1, 0, 0, 0, 0, 0, 0, 0, 0, 0)
    squares = radius*(radius+1)*(2*radius+1)//3
    answer = (width*origin + width*(width-1)//2)*squares
    return ("Symmetric staircase", n, (7, -7*origin, 7*width), "<=",
            (13, -13*origin, 13*width), charge, penalty, answer)


def cases():
    return (_sevenths(), _nearly_one(10**15 // 3),
            _descending(10**12 + 17, 10**14),
            _staircase(1_000_003, 50_000_001))
