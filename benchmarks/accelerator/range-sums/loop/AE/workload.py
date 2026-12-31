"""Total points across all leftward slides on a triangular board."""

from random import Random


SOURCE = "sum((base + rise * (start - step - 1)) * (step + 1) for row in range(n) for start in range(2 * row + 1) for distance in range(start + 1) for step in range(distance))"


def generate(seed, n):
    rng = Random(seed)
    return {"n": n, "base": rng.randint(1, 12), "rise": rng.randrange(7)}


def direct(params):
    n = params["n"]
    base = params["base"]
    rise = params["rise"]
    return sum((base + rise * (start - step - 1)) * (step + 1) for row in range(n) for start in range(2 * row + 1) for distance in range(start + 1) for step in range(distance))


def specialist(params):
    n = params["n"]
    square = n * n
    # The row of width w adds base*C(w+2,4) + 2*rise*C(w+2,5).
    # Both prefix polynomials vanish at n=0. Their first differences
    # give the two corresponding coefficients for w=2*n+1.
    flat = 3 * params["base"] * (4 * square + 5 * n - 1)
    ramp = params["rise"] * n * (8 * square - 17)
    return n * (square - 1) * (flat + ramp) // 90
