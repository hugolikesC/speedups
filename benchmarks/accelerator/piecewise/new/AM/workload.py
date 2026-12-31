"""Nightly storage charges for identical crates of uniforms awaiting dispatch."""

from random import Random


def generate(seed, n):
    contract = Random(seed)
    minimum = contract.randint(2, 5)
    capacity = contract.randint(12, 28)
    ordinary = contract.randint(70, 140)
    reduced = ordinary - contract.randint(15, 35)
    extra = contract.randint(6, 20)

    # A crate arriving before night x stays for n-x nights, including tonight.
    # With k crates in store, the booked nights still outstanding are k*(n+1-k).
    peak = (n + 1)**2 // 4
    percentage = contract.randint(40, 80)
    target = max(30, (peak * percentage + 99) // 100)

    stock = ("+", "x", 1)
    billable = ("if", "<", 0, 1, 1 - minimum, minimum, stock)
    rate = ("if", ">=", -1, n - 1, n - target, reduced, ordinary)
    overflow = ("if", ">", 0, 1, 1 - capacity, ("*", extra, ("-", stock, capacity)), 0)
    return n, ("+", ("*", billable, rate), overflow)


def direct(n, expr):
    """Apply the current rate, minimum rental and excess rack charge each night."""
    _, rent, overflow = expr
    _, billable, rate = rent
    minimum = billable[5]
    target = n - rate[4]
    reduced, ordinary = rate[5], rate[6]
    _, extra, excess = overflow[5]
    capacity = excess[2]

    total = 0
    end = n + 1
    for crates in range(1, end):
        price = reduced if crates * (end - crates) >= target else ordinary
        total += price * (minimum if crates < minimum else crates)
        if crates > capacity:
            total += extra * (crates - capacity)
    return total
