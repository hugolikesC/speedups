"""Signed cubic grid totals over half-planes, narrow bands and clipped polygons.

Each charge contains both mixed cubic terms with opposite signs. A symmetric
band on a square also tests cancellation down to a constant per grid point.
"""

from random import Random


def _region(kind, n, h, a, b, rng):
    if kind == 0:
        op = rng.choice(("<", "<=", ">", ">="))
        return f"x - y {op} shift", dict(shift=n // 2 - h // 2)
    if kind == 1:
        stop = max(0, n - 1) // 2 + max(0, h - 1) // 2 + 1
        return "low <= x + y and x + y < stop", dict(low=stop - rng.randint(1, 5), stop=stop)
    if kind == 2:
        # With an even multiplier an odd target leaves no lattice points.
        m = rng.choice((3, 4))
        target = 2 * (n // 8) + m * (h // 8) + rng.randrange(2)
        return (f"2*x + {m}*y == target and x >= left and y <= top",
                dict(target=target, left=n // 16, top=h // 3))
    if kind == 3:
        x0, y0 = n // 16, h // 16
        return ("a*x - b*y < gap and b*x + a*y <= cap and x >= left and y > bottom",
                dict(gap=a*x0 - b*y0 + 1, cap=b*x0 + a*y0, left=x0//2, bottom=y0//2 - 1))
    if kind == 4:
        x0, y0 = n // 6, h // 6
        line = 3*x0 - 2*y0
        width = min(x0, y0) // 2 + 1
        return ("3*x - 2*y >= line and 3*x - 2*y < stop and x+y > low "
                "and x+y <= high and y >= edge",
                dict(line=line, stop=line + rng.randint(1, 4), low=x0+y0-width,
                     high=x0+y0+width, edge=y0//2))
    x0, y0 = n // 5, h // 5
    radius = min(x0, y0) // 2 + 1
    return ("x + 2*y >= low and x + 2*y <= high and 2*x - y > left "
            "and 2*x - y < right and x <= east and y <= north",
            dict(low=x0+2*y0-radius, high=x0+2*y0+radius, left=2*x0-y0-radius,
                 right=2*x0-y0+radius, east=x0+radius//3, north=y0+radius//3))


def cases(seed):
    """Cross eight polynomial forms with six regions, alternating grid sizes."""
    rng = Random(seed)
    weights = (
        "a*x**2*y - b*x*y**2 + c*(x-y) - d",
        "c*(x+y) - x*y*(a*x-b*y) - d",
        "(x-y)*(a*x*y - b*(x+y)) - c*y - d",
        "(a*x - b*y)*(x+y)**2 + c*x - d",
        "a*(x-y)**3 + b*(x**2-y**2) - c*(x-y) - d",
        "(x+a)*(y-b)*(y-x) + c*(x+y) - d",
        "(x**2-y**2)*(a*x+b*y) + c*(x-y)**2 - d",
        "a*x*(y-b)**2 - b*y*(x+c)**2 - d",
    )
    small = ((0, 0), (1, 79), (0, 73), (80, 0), (1, 1), (80, 1), (80, 80))
    limit = 10**15
    for i, weight in enumerate(weights):
        for kind in range(6):
            k = 3*i + kind//2
            if (i + kind) % 2 == 0:
                n, h = small[k] if k < len(small) else (rng.randint(2, 80), rng.randint(2, 80))
            elif k % 4 == 0:
                n = h = limit
            elif k == 1:
                n, h = limit, 97
            elif k == 2:
                n, h = 101, limit
            else:
                n, h = rng.randint(81, limit), rng.randint(81, limit)
            a, b = rng.randint(4, 7), rng.randint(4, 7)
            guard, bounds = _region(kind, n, h, a, b, rng)
            params = dict(n=n, h=h, a=a, b=b, c=rng.randint(1, 13), d=rng.randint(1, 31))
            params.update(bounds)
            yield f"sum({weight} for x in range(n) for y in range(h) if {guard})", params
