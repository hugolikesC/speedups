"""Cost the cheapest parcel offers by sorting only distinct unit prices.

Keep volumes at each price in submission order. All complete price groups
can be billed with one multiplication each. Only the group containing the
last award might need a prefix, so ties there go to the earliest bidders.
"""

from collections import defaultdict
from operator import mul


def total(prices, volumes, k):
    if k <= 0:
        return 0
    count = min(len(prices), len(volumes))
    if k >= count:
        return sum(map(mul, prices, volumes))
    if k == 1:
        lowest = min(prices) if count == len(prices) else min(prices[:count])
        return lowest * volumes[prices.index(lowest)]

    groups = defaultdict(list)
    for price, parcels in zip(prices, volumes):
        groups[price].append(parcels)

    cost = 0
    for price in sorted(groups):
        group = groups[price]
        if k < len(group):
            cost += price * sum(group[:k])
            break
        cost += price * sum(group)
        k -= len(group)
        if not k:
            break
    return cost
