"""Engraving head travel for a grid of curved-edge test patterns."""


SOURCE = "sum(2 * (stroke + lift + growth * column + curve * (mark - row) * (mark - row)) for row in range(n) for column in range(n) for mark in range(2 * row + 1))"


def generate(seed, n):
    """Select four machine settings in whole micrometres."""
    setting, clearance = divmod(seed * 7919, 9)
    setting, length = divmod(setting, 17)
    setting, increment = divmod(setting, 11)
    return {
        "n": n,
        "stroke": 500 + 25 * length,
        "lift": 50 + 5 * clearance,
        "growth": 10 + 5 * increment,
        "curve": 1 + setting % 7,
    }


def direct(params):
    n = params["n"]
    stroke = params["stroke"]
    lift = params["lift"]
    growth = params["growth"]
    curve = params["curve"]
    return sum(
        2 * (stroke + lift + growth * column + curve * (mark - row) * (mark - row))
        for row in range(n)
        for column in range(n)
        for mark in range(2 * row + 1)
    )


def specialist(params):
    n = params["n"]
    # Each column has n*n strokes. An offset k and its negative each
    # occur in n-k rows for 0 < k < n. Their squared offsets therefore
    # sum to 2 * sum((n-k)*k*k) = n*n*(n*n-1)/6 per column.
    base = params["stroke"] + params["lift"]
    change = 3 * params["growth"] + (n + 1) * params["curve"]
    return n * n * n * (6 * base + (n - 1) * change) // 3
