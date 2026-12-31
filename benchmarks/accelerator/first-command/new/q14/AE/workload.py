"""Foil rule lengths for accordion-fold leaflet proofs."""

SOURCE = "sum(pitch * (extra + 1 - left + mark) + inset for extra in range(n) for left in range(extra + 2) for right in range(extra + 2) for mark in range(left + right + 1))"


def generate(seed, n):
    """Choose a repeatable panel width and locator inset in millimetres."""
    pitch = 60 + 5 * ((11 * seed + 3) % 19)
    inset = 4 + (7 * seed + seed // 19) % 13
    return {"n": n, "pitch": pitch, "inset": inset}


def direct(params):
    n = params["n"]
    pitch = params["pitch"]
    inset = params["inset"]
    return sum(
        pitch * (extra + 1 - left + mark) + inset
        for extra in range(n)
        for left in range(extra + 2)
        for right in range(extra + 2)
        for mark in range(left + right + 1)
    )


def specialist(params):
    """Pair reflected designs and sum the resulting polynomial exactly."""
    # With j - 1 panels on each side, j choices per extent give j**3
    # marked designs. Swap left and right and map mark to left + right
    # minus mark. The two panel indices sum to 2 * (j - 1).
    # The physical inset stays the same in every marked panel.
    top = params["n"] + 1
    pair = top * (top + 1)
    triangular = pair // 2
    cubes = triangular * triangular
    fourths = pair * (2 * top + 1) * (3 * pair - 1) // 30
    # j starts at 2. The j = 1 term contributes just one inset.
    return params["pitch"] * (fourths - cubes) + params["inset"] * (cubes - 1)
