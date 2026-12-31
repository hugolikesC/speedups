"""Count raw readings visited by a sweep of two-stage rolling averages."""

SOURCE = "sum((span - outer + 1) * (2 * initial + growth * (2 * (end - tap) - (span - outer))) for end in range(n) for span in range(end + 1) for outer in range(span + 1) for tap in range(outer + 1))"


def generate(seed, n):
    """Select a starting probe count and the number added per tick."""
    if type(n) is not int or not 0 <= n <= 10**12:
        raise ValueError("n must be an integer between 0 and 10**12")
    if type(seed) is not int:
        raise TypeError("seed must be an integer")
    policy, growth = divmod(seed, 5)
    initial = 1 + policy % 48
    return {"n": n, "initial": initial, "growth": growth}


def direct(params):
    n = params["n"]
    initial = params["initial"]
    growth = params["growth"]
    # The inner window runs from end - tap - (span - outer) to end - tap.
    # Its reading count is the window width times the mean endpoint count.
    return sum(
        (span - outer + 1) * (2 * initial + growth * (2 * (end - tap) - (span - outer)))
        for end in range(n)
        for span in range(end + 1)
        for outer in range(span + 1)
        for tap in range(outer + 1)
    )


def specialist(params):
    n = params["n"]
    if n == 0:
        return 0
    # C(n+4, 5) counts visits to raw ticks. Pair the outer two factors
    # of the numerator, then use (n+1)(n+3) = n(n+4) + 3.
    ends = n * (n + 4)
    visits = ends * (ends + 3) * (n + 2) // 120
    # Complementary visits read ticks t and n-1-t.
    return visits * (2 * params["initial"] + (n - 1) * params["growth"])
