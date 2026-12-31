"""Timber volume for a stepped display shelf, in cubic millimetres."""

from random import Random


SOURCE = (
    "sum(width * depth * (thickness + layer * rise) "
    "for bay in range(n) for layer in range(bay + 1) "
    "for row in range(layer + 1) for block in range(bay + row + 1))"
)


def generate(seed, n):
    stock = Random(seed)
    return {
        "n": n,
        "width": 10 * stock.randint(5, 12),
        "depth": 5 * stock.randint(7, 16),
        "thickness": stock.randint(12, 24),
        "rise": stock.randint(0, 3),
    }


def direct(params):
    n = params["n"]
    width = params["width"]
    depth = params["depth"]
    thickness = params["thickness"]
    rise = params["rise"]
    return sum(width * depth * (thickness + layer * rise)
               for bay in range(n) for layer in range(bay + 1)
               for row in range(layer + 1) for block in range(bay + row + 1))


def specialist(params):
    n = params["n"]
    # After summing rows, each layer has (layer + 1) * (bay + 1 + layer/2)
    # blocks. Sum their count and layer indices with a common denominator.
    size = n * (n + 1) * (n + 2)
    height = 20 * n * params["thickness"] + (n - 1) * (11 * n + 3) * params["rise"]
    return params["width"] * params["depth"] * size * height // 120
