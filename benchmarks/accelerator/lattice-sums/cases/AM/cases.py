"""Nearly horizontal lines on opposite sides of zero, then long ties.

Each answer uses the exact runs of integer levels. A numerator of zero
still belongs to level zero. Even a tiny negative numerator belongs to
level -1 when its magnitude is less than the divisor.
"""


def _triangle(k):
    return k*(k+1)//2


def _squares(k):
    return k*(k+1)*(2*k+1)//6


def _build(n, m, k):
    # At x=0..6 the levels are (-1,0), so (x-y)^2 gives squares 1..7.
    # From x=7 through 136 both are zero and the charge is x+1.
    small = (
        "Seven ticks below zero", 137, (1, -7, 257), "<", (2, 1, 281),
        (0, 0, 0, 1, -2, 1, 0, 0, 0, 0),
        (1, 1, 0, 0, 0, 0, 0, 0, 0, 0),
        _squares(7) + _triangle(137) - _triangle(7),
    )

    # The first pair is (-1,0), the last (0,1). Their (x+y)^2 costs
    # are 1 and (n-1)^2. All intervening pairs are (0,0), giving a
    # sum of cubes from 1 through n-2, times the maximum coefficient.
    endpoints = (
        "Two unequal endpoints", n, (1, -1, n-1), "==", (1, 1, n),
        (0, 0, 0, 0, 0, 0, 10**6, 0, 0, 0),
        (0, 0, 0, 1, 2, 1, 0, 0, 0, 0),
        1 + (n-1)**2 + 10**6 * _triangle(n-2)**2,
    )

    # The right level stays at -1. The left is 0 through x=m, -1
    # through x=3m inclusive, then -2. The real lines cross at 2m+1
    # inside the tie. Outside it (x+1)*(y+1)^2 is just x+1. Replace
    # the tied terms by y*(x+1)^2, the negatives of squares.
    lo, hi = m+1, 3*m+1
    falling = (
        "Crossing inside row minus one", 4*m, (-1, m, 2*m), "!=", (-1, -1, 4*m),
        (1, 1, 2, 0, 2, 1, 0, 0, 1, 0),
        (0, 0, 1, 0, 2, 0, 0, 1, 0, 0),
        _triangle(4*m) - (_triangle(hi)-_triangle(lo))
        - (_squares(hi)-_squares(lo)),
    )

    # Opposite slopes give (-1,0) at x=0, then (0,0) through x=3k-1,
    # then (0,-1). Write D(x)=(x+1)^4-x^4. The two charges are
    # 175*D(x)+y and -81*D(x). The telescoping terms cancel exactly
    # since 175*3^4 = 81*(4^4-3^4). Only the first y contributes.
    cancel = (
        "One unit survives cancellation", 4*k, (1, -1, 4*k), "<=", (-1, 3*k-1, 4*k),
        (175, 700, 1, 1050, 0, 0, 700, 0, 0, 0),
        (-81, -324, 0, -486, 0, 0, -324, 0, 0, 0),
        -1,
    )
    return small, endpoints, falling, cancel


def cases():
    return _build(10**15, 10**14 + 1, 10**13 + 7)
