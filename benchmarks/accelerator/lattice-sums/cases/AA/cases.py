"""Paired schedules with slope numerators exactly one unit apart.

Each pair shares a divisor. The unrounded lines cross inside the run.
The descriptions use y and z for their respective floors. The helpers
sum squares and cubes from 1 through k, including the empty sum at zero.
"""


def _squares(k):
    return k*(k+1)*(2*k+1)//6


def _cubes(k):
    return (k*(k+1)//2)**2


def _thirds(h):
    # For x = 3j+t, y=j and z=j+floor((2h*t+x-2h)/(6h)).
    # All marks in [2h,4h) tie. Only multiples of three below 2h
    # have y>z. Each costs 1+3j extra over a baseline of one per mark.
    n = 6*h
    m = (2*h+2)//3
    yes = (2, 0, 3, 0, 0, 0, 0, 0, 0, 0)
    no = (1, 0, 0, 0, 0, 0, 0, 0, 0, 0)
    answer = n + m + 3*m*(m-1)//2
    return ("Every third mark", n, (2*h, h, n), ">", (2*h+1, -2*h, n),
            yes, no, answer)


def _descending(h):
    # Even x=2j has y=-j and z-y=floor((x-1)/(4h)).
    # Odd x=2j+1 has y=-j-1 and z-y=floor((2h+x-1)/(4h)).
    # Only x=0 and x=2h+1 disagree. They pay 1-x²y. In between,
    # every level from -1 through -h occurs twice and pays y³.
    n = 2*h+2
    yes = (0, 0, 0, 0, 0, 0, 0, 0, 0, 1)
    no = (1, 0, 0, 0, 0, 0, 0, -1, 0, 0)
    answer = 2 + (2*h+1)**2*(h+1) - 2*_cubes(h)
    return ("All but the endpoints", n, (-2*h, h, 4*h), "==",
            (1-2*h, -1, 4*h), yes, no, answer)


def _odd_period(h):
    # Both fractional parts have period n. At x=2j+1 both floors equal j.
    # At x=2j the offsets from j are floor((3h-j)/n) and floor((j-h)/n).
    # Every mark from 2h-1 through 6h+1 ties. Ties pay y, giving the
    # sum of 0 through 4h-1 on odd marks and h through 3h on even marks,
    # a total of 12h².
    # Untied marks pay (x-y)³, which is j³ before and (j+1)³ after.
    n = 8*h+1
    yes = (0, 0, 0, 0, 0, 0, 1, -3, 3, -1)
    no = (0, 0, 1, 0, 0, 0, 0, 0, 0, 0)
    answer = 12*h*h + _cubes(h-1) + _cubes(4*h+1) - _cubes(3*h+1)
    return ("Even marks on both sides", n, (4*h, 3*h, n), "!=",
            (4*h+1, -h, n), yes, no, answer)


def _near_unit(h):
    # Here z=x-1 except at zero. The offset y-x=floor((2h-2x)/d)
    # is zero through h, then -1 through 3h-1, then -2. The test
    # accepts just the final h positions, which pay (x-y)y² = 2y².
    # Elsewhere x-y contributes one for each of 2h-1 interior ties.
    n = 4*h
    d = n-1
    yes = (0, 0, 0, 0, 0, 0, 0, 0, 1, -1)
    no = (0, 1, -1, 0, 0, 0, 0, 0, 0, 0)
    answer = 2*h-1 + 2*(_squares(4*h-3) - _squares(3*h-3))
    return ("Strict tail near unit slope", n, (d-2, 2*h, d), "<",
            (d-1, 0, d), yes, no, answer)


def cases():
    return (_thirds(14), _descending(10**13+7),
            _odd_period(10**14+3), _near_unit(10**15//4))
