"""Shipping charges for a growing series of wholesale postcard orders.

A print shop pays for a shipping label, postage per card and handling per
box. Even a partly filled box costs the full handling rate. As dispatch
capacity fills, the contract raises that rate by a few microdollars per
successive order. All charges are kept in millionths of a dollar.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    capacity = rng.choice((100, 125, 160, 200, 250))
    first = rng.randint(40, 500)
    growth = rng.randint(1, 9)
    label = rng.randint(18, 42) * 10000
    postage = rng.randint(2, 6) * 100
    handling = rng.randint(30, 75) * 10000
    increase = rng.randint(1, 3)

    # The offset rounds up only when the last box contains leftover cards.
    offset = first + capacity - 1
    # Postage follows the card count. Handling is (handling + increase*x)*y.
    costs = (label + first * postage, growth * postage, handling, 0, increase,
             0, 0, 0, 0, 0)
    return n, growth, offset, capacity, costs


def direct(n, a, b, d, c):
    first = b - d + 1
    postage = c[1] // a
    label = c[0] - first * postage
    handling, increase = c[2], c[4]
    total = 0
    for order in range(n):
        cards = first + order * a
        boxes, remainder = divmod(cards, d)
        if remainder:
            boxes += 1
        total += label + cards * postage + boxes * (handling + order * increase)
    return total
