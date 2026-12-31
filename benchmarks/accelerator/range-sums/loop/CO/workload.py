"""Finished wood volume for a catalogue of interlocking box dividers."""

from random import Random


SOURCE = "sum(thickness * (height + rise * level) * ((x + 1) * (y + 1) * (2 * cell + thickness) + (x + y + 2) * cell) for x in range(n) for y in range(x + 1) for level in range(n))"


def generate(seed, n):
    """Choose clear compartment width, plywood thickness and divider heights in mm."""
    if not 0 <= n <= 10**12:
        raise ValueError("invalid catalogue size")
    rng = Random(seed)
    return {
        "n": n,
        "cell": rng.choice((24, 30, 36, 42, 48)),
        "thickness": rng.choice((3, 4, 6)),
        "height": rng.choice((20, 24, 30, 36)),
        "rise": rng.choice((2, 4, 6)),
    }


def direct(params):
    n = params["n"]
    cell = params["cell"]
    thickness = params["thickness"]
    height = params["height"]
    rise = params["rise"]
    return sum(thickness * (height + rise * level) *
               ((x + 1) * (y + 1) * (2 * cell + thickness) + (x + y + 2) * cell)
               for x in range(n) for y in range(x + 1) for level in range(n))


def specialist(params):
    """Sum the heights separately and count each rotated layout once."""
    n = params["n"]
    if not n:
        return 0
    cell = params["cell"]
    thickness = params["thickness"]
    triangle = n * (n + 1) // 2
    heights = n * params["height"] + (triangle - n) * params["rise"]
    # Over 1 <= b <= a <= n, the sum of a+b is (n+1)*triangle.
    # The sum of a*b is triangle*(3*n+1)*(n+2)/12.
    length_factor = 12 * cell * (n + 1) + (2 * cell + thickness) * (3 * n + 1) * (n + 2)
    return thickness * heights * triangle * length_factor // 12
