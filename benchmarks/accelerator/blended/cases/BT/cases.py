"""Signed square and cube totals from pairs and triples of consecutive indices."""


def cases():
    limit = 10**15
    half = limit // 2
    k = (limit - 1) // 3
    square = ("*", "y", "y")
    cube = ("*", square, "y")

    # Dividing both coefficients and the divisor by half gives (-x-1)//2.
    # Each negative integer from -1 through -half occurs twice. Replace
    # just the final pair of cubes by squares.
    last_pair = ("if", "y", ">", 0, 1, half, cube, square)
    paired = 2*half**2 - 2*((half-1)*half//2)**2

    # For x = 3j, 3j+1, 3j+2 the magnitudes are 2j, 2j+1, 2j+2.
    # Before the final index every magnitude through 2k occurs once and
    # the even ones below 2k occur a second time. The tail adds a square.
    tail = ("if", "x", "==", 0, 1, -3*k, square, cube)
    stepped = -(k*(2*k+1))**2 - 8*(k*(k-1)//2)**2 + (2*k)**2

    # Every value from -m to m occurs twice. Interior cubes cancel in
    # opposite pairs and the two endpoint plateaus add four equal squares.
    m = 10**13
    endpoints = ("if", "y", "!=", 1, 0, -m*m, cube, square)

    # Three copies of -t through t, except the last positive copy is absent.
    # Sum negative cubes and nonnegative squares separately.
    t = 10**14
    across = ("if", "y", "<", 0, 1, 0, cube, square)
    mixed = -3*(t*(t+1)//2)**2 + t*(t+1)*(2*t+1)//2 - t*t

    # The accepted integers are 1-h and 2-h. With slope -3/2 the final
    # three values are 3-h, 1-h and -h, skipping the second root.
    h = 3*k
    adjacent = ("if", "y", "<=", 1, 2*h-3, (h-1)*(h-2), cube, 0)

    # At x = 7 and 8 the same y = 2 straddles the price change.
    # The first eight cubes sum to -35. The three remaining x*y^2
    # charges are 32, 81 and 160.
    late = ("if", "x", ">=", 0, 1, -8, ("*", "x", square), cube)
    crossing = ("if", "y", ">=", 0, 1, -2, late, cube)

    return (
        ("Last negative pair", limit, -half, -half, limit, last_pair, paired),
        ("One final third", limit, -2, 0, 3, tail, stepped),
        ("Symmetric pairs", 4*m+2, 1, -2*m, 2, endpoints, 4*m*m),
        ("Incomplete positive triple", 6*t+2, 1, -3*t, 3, across, mixed),
        ("Skipped adjacent root", 2*k+1, -3, 0, 2, adjacent, (1-h)**3),
        ("Price changes within a pair", 11, 2, -8, 3, crossing, 238),
    )
