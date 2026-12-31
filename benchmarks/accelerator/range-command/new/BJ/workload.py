"""Material cost for a catalogue of rectangular wayfinding panels."""

from random import Random


SOURCE = (
    "sum(board * (wide + 1) * (high + 1) + strip * (tip + 1)"
    " for wide in range(n) for high in range(wide + 1)"
    " for tip in range(wide + high + 2))"
)


def generate(seed, n):
    rng = Random(seed)
    return {"n": n, "board": rng.randint(8, 36), "strip": rng.randint(21, 84)}


def direct(params):
    n = params["n"]
    board = params["board"]
    strip = params["strip"]
    return sum(
        board * (wide + 1) * (high + 1) + strip * (tip + 1)
        for wide in range(n)
        for high in range(wide + 1)
        for tip in range(wide + high + 2)
    )


def specialist(params):
    n = params["n"]
    board = params["board"]
    strip = params["strip"]
    # For width w and height h the endpoint choices consume w*h*(w+h)
    # board squares and (w+h)*(w+h+1)/2 strip segments. Both are symmetric.
    product = n * (n + 1)
    return product * (n + 2) * (4 * board * product + strip * (7 * n + 5)) // 24
