"""Shop margin in cents after a capped charity pledge and transfer fees.

Daily sales rise by a fixed number of items. The shop donates per item
until it reaches the pledge, sending any final partial amount that day.
Each nonempty daily transfer incurs a separate fee outside the pledge.
"""

import random


def generate(seed, n):
    rng = random.Random(seed)
    opening = rng.randint(12, 60)
    growth = 2 * rng.randint(1, 3)
    gift = rng.choice((25, 50, 75, 100, 125))
    margin = rng.randint(150, 400)
    fee = rng.randint(15, 45)

    # Budget roughly a quarter to half of projected gifts for the first
    # month or shorter campaign, in whole dollars. The cap fits in a leaf.
    days = min(n, 30)
    forecast = gift * days * (opening + (days - 1) * (growth // 2))
    cap = 100 * rng.randint(forecast // 400, forecast // 200)

    sales = ("+", opening, ("*", growth, "x"))
    # Before day x, uncapped gifts total a*x*x + b*x. The even sales
    # increment keeps both coefficients integral. Once the cap is reached
    # the shop never sends another transfer.
    a = gift * (growth // 2)
    b = gift * opening - a
    prior = ("*", "x", ("+", ("*", a, "x"), b))
    payout = ("if", "<=", a, b + gift * growth, gift * opening - cap,
              ("*", gift, sales), ("-", cap, prior))
    transfer = ("if", ">=", a, b, -cap, 0, ("+", fee, payout))
    return n, ("-", ("*", margin, sales), transfer)


def direct(n, expr):
    _, gross, transfer = expr
    _, margin, sales = gross
    _, opening, (_, growth, _) = sales
    remaining = -transfer[4]
    _, fee, payout = transfer[6]
    gift = payout[5][1]

    total = 0
    for day in range(n):
        sold = opening + growth * day
        total += margin * sold
        paid = min(remaining, gift * sold)
        if paid:
            remaining -= paid
            total -= paid + fee
    return total
