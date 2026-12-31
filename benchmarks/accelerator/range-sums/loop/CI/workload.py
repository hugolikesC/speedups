"""Total forward work over placements of a sliding spring test fixture."""

from random import Random


SOURCE = "sum(2 * drag * (finish - start) + stiffness * (release - contact) * (release - contact) for finish in range(n) for release in range(finish) for contact in range(release) for start in range(contact))"


def generate(seed, n):
    if type(n) is not int or not 0 <= n <= 10**12:
        raise ValueError("n must be an integer from zero through one trillion")
    rng = Random(seed)
    return {"n": n, "drag": rng.randint(30, 750), "stiffness": rng.randint(2, 75)}


def direct(params):
    n = params["n"]
    drag = params["drag"]
    stiffness = params["stiffness"]
    return sum(2 * drag * (finish - start) + stiffness * (release - contact) * (release - contact)
               for finish in range(n)
               for release in range(finish)
               for contact in range(release)
               for start in range(contact))


def specialist(params):
    # Each of the three gaps sums to C(n+1, 5) across all placements.
    # The sum of squared compression lengths is (n-1) times that sum / 3.
    # Factor the five consecutive integers symmetrically about n-1.
    middle = params["n"] - 1
    square = middle * middle
    scale = 18 * params["drag"] + middle * params["stiffness"]
    return middle * (square - 1) * (square - 4) * scale // 360
