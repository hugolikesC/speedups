"""Loaded gripper travel for demonstrating every tile in a sample display."""

from random import Random


SOURCE = "sum(2 * (reach + spacing * stack + thickness * depth) for tray in range(n) for stack in range(tray + 1) for target in range(stack + 1) for depth in range(target + 1))"


def generate(seed, n):
    """Select the display dimensions in whole millimetres."""
    draw = Random(seed).randint
    return {
        "n": n,
        "reach": draw(120, 260),
        "spacing": draw(85, 150),
        "thickness": draw(4, 18),
    }


def direct(params):
    n = params["n"]
    reach = params["reach"]
    spacing = params["spacing"]
    thickness = params["thickness"]
    return sum(
        2 * (reach + spacing * stack + thickness * depth)
        for tray in range(n)
        for stack in range(tray + 1)
        for target in range(stack + 1)
        for depth in range(target + 1)
    )


def specialist(params):
    n = params["n"]
    if not n:
        return 0
    # The five gaps from 0 to n-1 through the four indices are symmetric.
    # Depth spans one gap, stack spans three. Both trips carry the tile.
    weighted = 5 * params["reach"] + (n - 1) * (3 * params["spacing"] + params["thickness"])
    # (n+1)*(n+2) = n*(n+3) + 2. Divide once after forming the full product.
    pair = n * (n + 3)
    return pair * (pair + 2) * weighted // 60
