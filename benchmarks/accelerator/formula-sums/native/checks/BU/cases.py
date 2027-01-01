"""Degree limits for squares, cubes and products of two integer quantities."""

from random import Random


# Use the second coordinate directly or replace it with one rounded line.
_MIXED = (
    # Cross the total-degree limit without exceeding it on either variable.
    "x**2 * y", "x**2 * y**2", "x**3*y", "x*y**3", "x * y ** 2",
    "-(x-y)**3", "(-x+y)**2*(x+y)", "(x-y)**2 * (x+y)**2",
    "(x*y)**2", "(x*y) ** 3", "(-y)**2 * (x-1)", "y**2*(x**2-1)",
    # A quadratic inside a power can have lower-degree terms as well.
    "(x**2+y)**2", "(x+y**2)**3", "(x*y + x - y + 1)**2",
    "((x-y)**2)**2", "(x*y-y*y+2)**3", "((x+y)**3-x)**2",
    # Early cancellation changes the degree seen by the next operation.
    "(x*y-y*x+x)**3", "(-x**2+x*x+y)**2", "((-x)**2+x*x+y)**2",
    "((x+y)**2-x*x-2*x*y-y*y+1)**3",
    "((x-y)**3-x**3+3*x**2*y-3*x*y**2+y**3+x)**2",
    "((x-y)**3-x**3+3*x**2*y-3*x*y**2+y**3+x*y)**2",
    # Left-to-right products versus overflow before cancellation or scaling.
    "0*x**3*y", "0*(x**3*y)", "(x-x)*y**2*x**2", "(x-x)*(y**2*x**2)",
    "(x*y)**2-(y*x)**2", "((y-y)*x**3+1)**3",
    "x**2*y - y*x*x + y**3", "(x**2*y-y*x*x+y)**3",
)


def cases(seed):
    rng = Random(seed)
    slope = rng.choice((-1, 1)) * rng.randint(1, 17)
    offset = rng.randint(-80, 80)
    divisor = rng.randint(2, 29)
    line = {"a": slope, "b": offset, "d": divisor}

    for grid in (True, False):
        axis = "y" if grid else "((a*x+b)//d)"
        params = {} if grid else line
        for text in _MIXED:
            yield text.replace("y", axis), params.copy(), grid

        # A single parameter decides whether a quadratic term survives.
        for power in (2, 3):
            for gap in (0, 1):
                k = rng.randint(-99, 99)
                text = f"((left_k-right_k)*x*{axis} + x - {axis}) ** {power}"
                yield text, dict(params, left_k=k, right_k=k+gap), grid

        # Mixed coefficients carry binomial factors of two or three.
        for power, single, mixed in ((2, 31622776, 22360679), (3, 100000, 69336)):
            for base, bound in ((f"scale*x + {axis}", single),
                                (f"scale*(x - {axis})", mixed)):
                for magnitude in (bound, bound+1):
                    scale = rng.choice((-magnitude, magnitude))
                    yield f"({base})**{power}", dict(params, scale=scale), grid

        # A power of a mixed expression versus powering the final factor.
        for power in (2, 3):
            k = rng.randint(1, 9)
            yield f"({k} * x * {axis}) ** ({power})", params.copy(), grid
            yield f"{k} * x * {axis} ** ({power})", params.copy(), grid

    # A numerator can simplify to the original line. Excess degree in an
    # earlier product still matters, even if a later factor is zero.
    for power in (2, 3):
        for tweak in ("x*x-x**2", "x*x+x**2", "(x**2)**2*0", "0*x**2*x**2"):
            base = f"((a*x + b + ({tweak})) // d)"
            yield f"(x+{base})**{power} - ((a*x+b)//d)", line.copy(), False

    # Exponentiation binds more tightly than a leading minus.
    for power in (2, 3):
        shift = rng.randint(1, 40)
        for term in ("-x**2", "(-x)**2", "-(x*x)", "+(-x*x)"):
            yield f"({term} + x*x + {shift}) ** {power}", {}, False
