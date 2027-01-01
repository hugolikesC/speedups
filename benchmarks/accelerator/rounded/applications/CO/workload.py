"""Bulk flour invoice balances for a bakery, summed in cent-days.

Day zero closes with an opening quantity below one rebate tier. Each later
day adds the same kilograms of flour. A complete tier earns a fixed credit.
Posting credit j also incurs a fee for checking all j entries on the rebate
ledger, including the new entry. Partial tiers earn no credit.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    daily = rng.randint(8, 16)
    tier = 250 * rng.randint(6, 10)
    opening = rng.randint(1, tier - 1)
    cents_per_kg = rng.randint(55, 180)
    credit = tier * rng.randint(6, 16)
    check_fee = 2 * rng.randint(1, 2)

    # After y full tiers the supplier has billed y*(y+1)//2 checks.
    # An even check fee makes both coefficients whole cents.
    half = check_fee // 2
    c = (opening * cents_per_kg, daily * cents_per_kg, half - credit,
         0, 0, half, 0, 0, 0, 0)
    return n, daily, opening, tier, c


def direct(n, a, b, d, c):
    # Record credits one at a time. Each delivery is smaller than one tier.
    balance, delivery_cost = c[0], c[1]
    credit = c[5] - c[2]
    check_fee = 2 * c[5]
    posted = 0
    total = 0
    for day in range(n):
        tiers = (b + a * day) // d
        if tiers > posted:
            posted = tiers
            balance += check_fee * posted - credit
        total += balance
        balance += delivery_cost
    return total
