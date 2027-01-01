"""Find what buyers pay in cents for n sold-out festival ticket releases.

Each release adds a fixed number of tickets to the previous batch size.
A sponsor funds a discount on every ticket in a batch only if the remaining
budget covers the entire batch. Later batches are larger, so the first miss
ends the offer. Budgets vary by up to one cent around a full batch boundary.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    first = rng.randint(6, 24)
    growth = rng.randint(1, 5)
    price = rng.randrange(2500, 12501, 250)
    discount = rng.randrange(100, 901, 100)
    releases = rng.randint(0, min(60, n + 1))
    seats = releases * first + growth * releases * (releases - 1) // 2
    budget = max(0, seats * discount + rng.choice((-1, 0, 1)))
    return n, first, growth, price, discount, budget


def total(n, first, growth, price, discount, budget):
    receipts = 0
    for i in range(n):
        batch = first + growth * i
        twice_sold = (i + 1) * (first + batch)
        receipts += (
            batch * (price - discount)
            if twice_sold * discount <= 2 * budget
            else batch * price
        )
    return receipts


def check(n, first, growth, price, discount, budget):
    # Track the sponsorship balance after each release.
    balance = budget
    batch = first
    receipts = 0
    for _ in range(n):
        receipts += batch * price
        subsidy = batch * discount
        if subsidy <= balance:
            balance -= subsidy
            receipts -= subsidy
        batch += growth
    return receipts
