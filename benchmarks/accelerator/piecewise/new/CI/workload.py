"""Daily warehouse penalties after a revision to outbound demand."""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    grace = rng.randint(1, 4)
    overflow = rng.randint(3200, 5500)
    emergency = overflow + rng.randint(6500, 9700)
    review = rng.randint(1000, 2500)

    revision = n // 3
    deadline = revision + grace
    # Outstanding pallets after day x equal (x - left) * (right - x)
    # from the forecast revision onward. The final day clears the backlog.
    left = revision - 1
    right = n - 1
    slope = left + right
    constant = -left * right
    daily = ("if", ">", -1, slope, constant - 72, emergency, overflow)
    inspection = ("if", "==", 0, 1, -deadline, review, 0)
    charge = ("if", ">", -1, slope, constant - 24, ("+", daily, inspection), 0)
    return n, ("if", "<", 0, 1, -deadline, 0, charge)


def direct(n, expr):
    """Accumulate penalties in cents, skipping the waived days."""
    start = -expr[4]
    charge = expr[6]
    _, daily, inspection = charge[5]
    slope = charge[3]
    standard_limit = -charge[4]
    emergency_limit = -daily[4]
    high, normal = daily[5:]
    review_day, review_fee = -inspection[4], inspection[5]

    total = 0
    if start <= review_day < n and review_day * (slope - review_day) > standard_limit:
        total = review_fee
    for day in range(start, n):
        load = day * (slope - day)
        if load > emergency_limit:
            total += high
        elif load > standard_limit:
            total += normal
    return total
