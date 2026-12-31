"""Service credit ledger for a batch of queued rendering tasks."""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    grace = rng.randint(3, 10)
    escalation = grace + rng.randint(12, 30)
    rate = rng.randint(1, 4)
    higher_rate = 2 * rate + rng.randint(0, 2)
    standard = rng.randint(1, 3)
    overload = standard + rng.randint(2, 6)
    share = rng.randint(12, 21)
    threshold = (share * n * n + 99) // 100

    # At dispatch, x minutes have elapsed and n-x tasks still await service.
    rebate = ("if", ">=", -1, n, -threshold, overload, standard)
    ordinary = ("*", rate, ("-", "x", grace))
    extended = (
        "+", rate * (escalation - grace),
        ("*", higher_rate, ("-", "x", escalation)),
    )
    delay = (
        "if", "<=", 0, 1, -grace, 0,
        ("if", "<=", 0, 1, -escalation, ordinary, extended),
    )
    return n, ("+", rebate, delay)


def direct(n, expr):
    _, rebate, delay = expr
    _, _, _, queue_size, negative_threshold, overload, standard = rebate
    threshold = -negative_threshold
    grace = -delay[4]
    tier = delay[6]
    escalation = -tier[4]
    rate = tier[5][1]
    _, accrued, extra = tier[6]
    higher_rate = extra[1]

    total = 0
    for x in range(n):
        total += overload if x * (queue_size - x) >= threshold else standard
        if x > escalation:
            total += accrued + higher_rate * (x - escalation)
        elif x > grace:
            total += rate * (x - grace)
    return total
