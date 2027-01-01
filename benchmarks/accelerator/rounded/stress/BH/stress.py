"""Exact and half-unit division with cancellation and large signed cubes."""


def _cubes(count, start, step):
    # Expand (start + step*k)^3 using the first three power sums.
    s = count * (count - 1) // 2
    t = s * (2 * count - 1) // 3
    return (count * start**3 + 3 * start**2 * step * s
            + 3 * start * step**2 * t + step**3 * s**2)


def cases():
    limit = 10**15

    # For y equal to limit, zero, then -limit, both y^3 and (x-1)y^2
    # cancel. The remaining x + 2*x^2*y sums to 3 - 8*limit.
    c = (0, 1, 0, 0, 0, -1, 0, 2, 1, 10**6)
    mirror = (3, -limit, limit, 1, c)

    # (2*y+3*x-5)^3 is -1 at each even x and zero at each odd x.
    # This includes negative odd numerators where truncation fails.
    c = (-125, 225, 150, -135, -180, -60, 27, 54, 36, 8)
    ties = (9, -3, 5, 2, c)

    # The expanded cube (y - m*x + h)^3 is exactly one at every point.
    m, h = 73, 61
    c = (h**3, -3*m*h*h, 3*h*h, 3*m*m*h, -6*m*h, 3*h,
         -m**3, 3*m*m, -3*m, 1)
    unit = (limit, m, 1 - h, 1, c)

    # For y=floor(a*(x-1)/2), x-y advances by 2-a within each parity.
    # The even sequence starts at ceil(a/2) and has one extra term.
    a = limit - 1
    c = (0, 0, 0, 0, 0, 0, 1, -3, 3, -1)
    split = (limit - 1, a, -a, 2, c)
    even = _cubes(limit // 2, limit // 2, 2 - a)
    odd = _cubes(limit // 2 - 1, 1, 2 - a)

    return (("mirror", mirror, 3 - 8 * limit), ("ties", ties, -5),
            ("unit", unit, limit), ("split", split, even + odd))
