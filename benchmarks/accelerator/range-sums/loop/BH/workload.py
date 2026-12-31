"""Nominal thread consumption across rectangular embroidery placements."""

SOURCE = "sum(2 * (across * (right - left + 1) + down * (bottom - top + 1)) + tails for right in range(n) for left in range(right + 1) for bottom in range(n) for top in range(bottom + 1))"


def generate(seed, n):
    """All lengths are in tenths of a millimetre."""
    settings, width = divmod(seed, 21)
    settings, height = divmod(settings, 21)
    _, finish = divmod(settings, 9)
    return {
        "n": n,
        "across": 10 + width,
        "down": 10 + height,
        "tails": 400 + 50 * finish,
    }


def direct(params):
    n = params["n"]
    across = params["across"]
    down = params["down"]
    tails = params["tails"]
    return sum(
        2 * (across * (right - left + 1) + down * (bottom - top + 1)) + tails
        for right in range(n)
        for left in range(right + 1)
        for bottom in range(n)
        for top in range(bottom + 1)
    )


def specialist(params):
    n = params["n"]
    q = n * (n + 1)
    # One axis has q/2 intervals with total length q*(n+2)/6.
    # Pair each horizontal interval with every vertical interval.
    steps = params["across"] + params["down"]
    return q * q * (2 * steps * (n + 2) + 3 * params["tails"]) // 12
