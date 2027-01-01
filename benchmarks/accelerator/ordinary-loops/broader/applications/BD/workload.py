"""Budget a round of bids for standard parcel deliveries.

Each offer specifies a price in cents per parcel and a number of parcels
the carrier will deliver. The buyer awards up to k offers by unit price,
giving earlier submissions priority at equal prices. The result is the
cost in cents of taking every selected offer at its full volume.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    # Quotes in quarter-dollar steps often tie despite different volumes.
    prices = [rng.randrange(250, 1501, 25) for _ in range(n)]
    volumes = [rng.randrange(5, 105, 5) for _ in range(n)]
    # Small rounds have room for at least three awards.
    k = max(3, n * rng.randint(10, 25) // 100)
    return prices, volumes, k


def total(prices, volumes, k):
    if k <= 0:
        return 0
    offers = sorted(zip(prices, volumes), key=lambda offer: offer[0])
    return sum(price * parcels for price, parcels in offers[:k])


def check(prices, volumes, k):
    # Rank each offer by counting how many would be chosen before it.
    cost = 0
    for i, price in enumerate(prices):
        ahead = 0
        for j, other in enumerate(prices):
            if other < price or (other == price and j < i):
                ahead += 1
        if ahead < k:
            cost += price * volumes[i]
    return cost
