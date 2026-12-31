"""Service accruals over a compressor lease, in hundredths of a cent."""

from random import Random


def generate(seed, n):
    """Build a synthetic tariff for n planned operating hours."""
    rng = Random(seed)
    hourly = 100 * rng.randint(80, 220)
    break_in = rng.choice((25, 50, 75, 100))
    credit = 100 * rng.randint(10, 35)
    inspection = 10_000 * rng.randint(50, 95)
    ordinary = rng.randint(1, 4)
    late = ordinary + rng.randint(1, 3)

    # Hour h = x + 1 contributes h wear points. At its close, twice the
    # accumulated points equal (x + 1)(x + 2). Include equality at halfway.
    points = n * (n + 1) // 2
    rate = ("if", ">=", 1, 3, 2 - points, late, ordinary)
    accrual = ("*", ("+", "x", 1), rate)
    rebate = ("if", "<", 0, 1, -break_in, -credit, 0)
    visit = ("if", "==", 0, 1, 1 - break_in, inspection, 0)
    return n, ("+", ("+", hourly, accrual), ("+", rebate, visit))


def direct(n, expr):
    """Charge every completed hour using the tariff encoded by generate."""
    _, charges, adjustments = expr
    _, hourly, accrual = charges
    rate = accrual[2]
    points = 2 - rate[4]
    late, ordinary = rate[5], rate[6]
    _, rebate, visit = adjustments
    last_credit = -rebate[4]
    reduced = hourly + rebate[5]
    visit_hour, fee = 1 - visit[4], visit[5]

    total = 0
    for hour in range(1, n + 1):
        base = reduced if hour <= last_credit else hourly
        price = late if hour * (hour + 1) >= points else ordinary
        total += base + hour * price
        if hour == visit_hour:
            total += fee
    return total
