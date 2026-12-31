"""Exact collection charges for the orchard lane generator."""

from math import isqrt


def solve(params):
    n = params["n"]
    if not n:
        return 0
    truck = params["truck"]
    standard = params["packing"] + truck
    if n <= 2:
        # With a unit span, plot zero is the only delivery. It is heavy
        # and lies exactly on the cart limit. Plot one is the aisle.
        return params["heavy"] * standard

    # The discriminant is the square of the distance between band ends.
    # Removing the aisle leaves exactly that many high-volume plots.
    combined = params["band_b"]
    width = isqrt(combined * combined + 4 * params["band_c"])
    normal = params["normal"]
    extra = params["heavy"] - normal
    cartons = (n - 1) * normal + width * extra
    total = cartons * standard

    # Distances are integral. Subtracting one before taking the root
    # excludes plots exactly on the transfer yard's service boundary.
    radius = isqrt(params["gap_c"] - params["yard_c"] - 1)
    if radius:
        aisle = -params["gap_b"] // 2
        left = aisle - (combined - width) // 2
        right = width - left
        high = min(left, radius) + min(right, radius)
        by_cart = 2 * radius * normal + high * extra
        total -= by_cart * (truck - params["cart"])

    # Positions gate + 1 through n - 1 form an arithmetic progression.
    gate = -params["gate_c"]
    beyond = n - 1 - gate
    return (total + beyond * params["dispatch"]
            + beyond * (n + gate) * params["travel"] // 2)
