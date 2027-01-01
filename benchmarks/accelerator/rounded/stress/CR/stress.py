"""Large signed starting offsets in rounded cubic totals."""


def _cubes(count, start, step):
    # Expand (start + step*t)^3 and sum powers at t from 0 to count-1.
    tri = count * (count - 1) // 2
    return (count * start**3 + 3 * start**2 * step * tri
            + start * step**2 * tri * (2 * count - 1) + step**3 * tri**2)


def cases():
    limit = 10**15

    # The first quotient rounds down. The second is an exact negative integer.
    edge = (2, 1, -limit, 3, (0, 0, 0, 0, 0, 0, 0, -5, 7, 1000000))
    k = 333333333333333
    boundary = -1000000 * ((k + 1)**3 + k**3) + 7*k*k + 5*k

    # Put t = x - 100. Then y = -step*t and opposite t cancel the
    # odd terms in 1000000*y^3 + (t+1)*y^2, leaving the sum of y^2.
    step = 10**13
    symmetric = (201, -step, limit, 1, (0, 0, 0, 0, 0, -99, 0, 0, 1, 1000000))
    squares = step**2 * 100 * 101 * 201 // 3

    # The cost is 83333*(x+2y)^3. The quantity cubed is limit at even
    # positions and limit-1 at odd positions, each occurring half the time.
    half = limit // 2
    paired = (limit, -1, limit, 2, (0, 0, 0, 0, 0, 0, 83333, 499998, 999996, 666664))
    pairs = 83333 * half * (limit**3 + (limit - 1)**3)

    # For x = 2t or 2t+1 the two progressions have the same slope.
    # The first odd numerator is -1. The last position is even.
    slope = limit - 1
    growing = (limit - 1, slope, -limit, 2, (0,)*9 + (-1000000,))
    cubes = _cubes(half, -half, slope) + _cubes(half - 1, -1, slope)

    return (
        ("boundary", edge, boundary),
        ("symmetric", symmetric, squares),
        ("paired", paired, pairs),
        ("growing", growing, -1000000 * cubes),
    )
