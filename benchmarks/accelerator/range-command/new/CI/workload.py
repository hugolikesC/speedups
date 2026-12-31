"""Walking distance from marked queue positions to a venue check-in desk."""

from random import Random


SOURCE = "sum(front + place * spacing for holders in range(n) for guests in range(holders + 1) for place in range(holders + guests))"


def generate(seed, n):
    if type(n) is not int or not 0 <= n <= 10**12:
        raise ValueError("n must be an integer between zero and one trillion")
    rng = Random(seed)
    return {"n": n, "front": 50 * rng.randint(12, 36), "spacing": 50 * rng.randint(9, 22)}


def direct(params):
    n = params["n"]
    front = params["front"]
    spacing = params["spacing"]
    return sum(front + place * spacing
               for holders in range(n)
               for guests in range(holders + 1)
               for place in range(holders + guests))


def specialist(params):
    n = params["n"]
    # Across all count pairs there are 3*C(n+1,3) front distances
    # and C(n+1,3) + 7*C(n+1,4) intervals between marked positions.
    return n * (n * n - 1) * (12 * params["front"] + (7 * n - 10) * params["spacing"]) // 24
