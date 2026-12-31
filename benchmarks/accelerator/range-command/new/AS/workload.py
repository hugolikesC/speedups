"""Total mass in grams of a stepped display made from weighted tiles."""

from random import Random


SOURCE = "sum(tile + layer * ballast for row in range(n) for column in range(row + 1) for layer in range(row + column + 1))"


def generate(seed, n):
    if type(n) is not int or not 0 <= n <= 10**12:
        raise ValueError("row count outside the supported range")
    draw = Random(seed).getrandbits
    return {"n": n, "tile": 48 + draw(6), "ballast": 1 + draw(2)}


def direct(params):
    n, tile, ballast = params["n"], params["tile"], params["ballast"]
    return sum(tile + layer * ballast for row in range(n) for column in range(row + 1) for layer in range(row + column + 1))


def specialist(params):
    n, tile, ballast = params["n"], params["tile"], params["ballast"]
    # Row r has (r+1)(3r+2)/2 tiles and r(r+1)(7r+5)/6 inserts.
    # Sum both row counts and collect the common factor before division.
    return n * (n + 1) * (12 * n * tile + (n - 1) * (7 * n + 2) * ballast) // 24
