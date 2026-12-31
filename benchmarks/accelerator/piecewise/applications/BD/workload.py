"""Carrier incentive payouts for a merchant with steadily growing dispatches."""

from random import Random


def generate(seed, n):
    draw = Random(seed).randint
    opening = draw(30, 75)
    g = draw(1, 2)
    forecast = n * (opening + g * (n - 1))
    lower = max(1, (forecast * draw(13, 18) + 99) // 100)
    upper = max(lower + 1, (forecast * draw(34, 42) + 99) // 100)
    standard = draw(5, 15)
    premium = standard + draw(5, 10)
    bonus = 100 * draw(15, 60)

    # Before day x, completed shipments total g*x*x + (opening-g)*x.
    parcels = ("+", opening, ("*", 2*g, "x"))
    ordinary = ("if", ">=", g, opening-g, -lower, ("*", standard, parcels), 0)
    # Inside the upper tier, only its first day had fewer than upper
    # shipments at the start of the previous day.
    activation = ("if", "<", g, opening-3*g, 2*g-opening-upper, bonus, 0)
    enhanced = ("+", ("*", premium, parcels), activation)
    return n, ("if", ">=", g, opening-g, -upper, enhanced, ordinary)


def direct(n, expr):
    _, _, _, _, negative_upper, enhanced, ordinary = expr
    _, (_, premium, parcels), activation = enhanced
    upper = -negative_upper
    lower = -ordinary[4]
    standard = ordinary[5][1]
    bonus = activation[5]
    today = parcels[1]
    gain = parcels[2][1]

    paid = completed = 0
    for _ in range(n):
        if completed >= upper:
            paid += premium * today + bonus
            bonus = 0
        elif completed >= lower:
            paid += standard * today
        completed += today
        today += gain
    return paid
