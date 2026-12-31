"""Loaded travel work for a tethered workshop tile cart, in microjoules."""

SOURCE = "sum(half_pitch * (2 * rolling + drag * (2 * step + 1)) for row in range(n) for column in range(n) for step in range(row + column))"


def generate(seed, n):
    if type(n) is not int or not 0 <= n <= 10**12:
        raise ValueError("invalid grid size")
    half_pitch = (100, 150, 200, 225, 250, 300)[seed % 6]
    rolling = 12_000 + 250 * ((17 * seed + seed // 6) % 73)
    # Synthetic tether drag of 200 to 600 millinewtons per metre.
    rate = 2 + (7 * seed + seed // 9) % 5
    drag = half_pitch * rate // 5
    return {"n": n, "half_pitch": half_pitch, "rolling": rolling, "drag": drag}


def direct(params):
    n = params["n"]
    half_pitch = params["half_pitch"]
    rolling = params["rolling"]
    drag = params["drag"]
    return sum(half_pitch * (2 * rolling + drag * (2 * step + 1)) for row in range(n) for column in range(n) for step in range(row + column))


def specialist(params):
    n = params["n"]
    # For d = row + column the first d odd numbers sum to d squared.
    # Over the square, sum(d) = n*n*(n-1) and sum(d*d) = sum(d)*(7*n-5)/6.
    distance = n * n * (n - 1)
    weighted = 12 * params["rolling"] + (7 * n - 5) * params["drag"]
    return params["half_pitch"] * distance * weighted // 6
