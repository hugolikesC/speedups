"""Handling and duplicate review charges for a single returns manifest."""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    opening = rng.randint(450000, 950000)
    handling = rng.randint(320000, 750000)
    credit = rng.randint(50000, 185000)
    covered = (n * rng.randint(20, 75) + 99) // 100
    included = (n * (n - 1) // 2) * rng.randint(25, 70) // 100
    standard = rng.randint(1, 4)
    overage = standard + rng.randint(1, 3)

    setup = ("if", "==", 0, 1, 0, opening, 0)
    rebate = ("if", "<", 0, 1, -covered, -credit, 0)
    rate = ("if", "<=", 1, 1, -2 * included, standard, overage)
    return n, ("+", setup, ("+", ("+", handling, rebate), ("*", "x", rate)))


def direct(n, expr):
    if n == 0:
        return 0
    _, setup, (_, (_, handling, rebate), (_, _, rate)) = expr
    total = setup[5]
    covered = -rebate[4]
    reduced, ordinary = handling + rebate[5], handling + rebate[6]
    threshold, standard, overage = -rate[4], rate[5], rate[6]
    for x in range(n):
        price = standard if x * (x + 1) <= threshold else overage
        total += (reduced if x < covered else ordinary) + x * price
    return total
