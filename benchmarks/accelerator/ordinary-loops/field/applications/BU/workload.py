"""Find the millilitres of paint to order for a series of square panels.

Sides increase by one millimetre per panel. Colours repeat in palette order,
with prices in cents per mL. Each coat covers 10,000 square millimetres per
mL and is mixed separately, rounding up to a whole mL. Every panel gets one
coat. Apply a second if its price including tax fits a budget in cents per
square metre of panel.

The job has a tax-free allowance in cents, possibly zero. Purchases use
it in order. Each coat incurs 10% tax on the portion of its price above
the remaining allowance, rounded to the nearest cent with halves up.
"""

from itertools import cycle
from random import Random


def generate(seed, n):
    rng = Random(seed)
    first_mm = rng.randint(400, 1000)
    prices = rng.sample(range(2, 7), 5)
    allowance = rng.choice((0, 500, 1500, 5000, 10000))
    budget = 100 * rng.randint(3, 5) + rng.randint(8, 28)
    return n, first_mm, prices, allowance, budget


def total(n, first_mm, prices, allowance, budget):
    volume = 0
    for side, price in zip(range(first_mm, first_mm + n), cycle(prices)):
        area = side * side
        dose = (area + 9999) // 10000
        cost = dose * price
        volume += dose
        allowance = max(0, allowance - cost)

        # Quote the second coat using the exemption left after the first.
        taxable = max(0, cost - allowance)
        tax = (taxable + 5) // 10
        if cost + tax <= budget * area // 1_000_000:
            volume += dose
            allowance = max(0, allowance - cost)
    return volume


def check(n, first_mm, prices, allowance, budget):
    # For a small job, track each purchase and count taxable cents directly.
    purchases = []
    spent = 0
    for i in range(n):
        area = (first_mm + i) ** 2
        whole, scrap = divmod(area, 10000)
        amount = whole + (scrap > 0)
        price = amount * prices[i % len(prices)]
        for coat in (1, 2):
            cents = range(spent + 1, spent + price + 1)
            taxable = sum(cent > allowance for cent in cents)
            tax, fraction = divmod(taxable, 10)
            gross = price + tax + (fraction >= 5)
            if coat == 1 or gross * 1_000_000 <= area * budget:
                spent += price
                purchases.append(amount)
    return sum(purchases)
