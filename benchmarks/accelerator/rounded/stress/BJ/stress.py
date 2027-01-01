"""Translated cubes with signed rounding, cancellation and large totals."""


def _cube(k, p, q):
    # Coefficients of (k + p*x + q*y)^3 in increasing total degree.
    return (k**3, 3*k*k*p, 3*k*k*q, 3*k*p*p, 6*k*p*q, 3*k*q*q,
            p**3, 3*p*p*q, 3*p*q*q, q**3)


def cases():
    # The cube bases repeat -1, -3, 1. The last two complete a partial cycle.
    partial = (11, -5, 7, 3, _cube(-13, 10, 6))
    partial_sum = 3 * (-1 - 27 + 1) - 1 - 27

    # Crossing zero at 128 jumps from -1 to 0 in y. The bases run from
    # -101 through 155 with 27 missing. Sum cubes via squared triangulars.
    limit = 10**15
    missing = (256, 1, -128, limit, _cube(-100, 1, 1))
    missing_sum = (155*156//2)**2 - (101*102//2)**2 - 27**3

    # x+y is -1 before the cut and zero from the cut onward. Two extra
    # negative cubes survive cancellation of the opposite 34 cubed charges.
    cut = limit//2 + 1
    opposed = (limit, 1-limit, -cut, limit, _cube(34, 68, 68))

    # For x = 7*j + t each base is an arithmetic progression in j.
    # Sum its cube using the first three ordinary power sums of j.
    m = 10**14
    grouped = (7*m, limit, -limit, 7, _cube(-19, -29, 37))
    step = 37*limit - 29*7
    s = m*(m-1)//2
    squares = s*(2*m-1)//3
    grouped_sum = 0
    for t in range(7):
        base = -19 - 29*t + 37*((limit*(t-1))//7)
        grouped_sum += (m*base**3 + 3*base**2*step*s
                        + 3*base*step**2*squares + step**3*s*s)

    return (("partial", partial, partial_sum),
            ("missing", missing, missing_sum),
            ("opposed", opposed, -2*34**3),
            ("grouped", grouped, grouped_sum))
