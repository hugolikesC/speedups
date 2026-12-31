"""Exact consumable cost for the fixed workshop query."""

from bisect import bisect_left, bisect_right
from itertools import accumulate


def solve(data):
    bookings = data["bookings"]
    rules = data["rules"]
    contents = data["contents"]
    if not bookings or not rules or not contents:
        return 0

    if len(rules) == 1:
        threshold, kind, copies, _ = rules[0]
        price = sum(q * p for k, _, q, p in contents if k == kind)
        if not price or not copies:
            return 0
        return copies * price * sum(s for _, a, s, _ in bookings if a >= threshold)

    prices = {}
    price = prices.get
    for kind, _, units, cents in contents:
        prices[kind] = price(kind, 0) + units * cents

    if len(bookings) == 1:
        _, attendance, sessions, _ = bookings[0]
        return sessions * sum(copies * price(kind, 0)
                              for level, kind, copies, _ in rules if level <= attendance)

    # A rule adds its cost at its own threshold and at all higher attendances.
    changes = {}
    change = changes.get
    for level, kind, copies, _ in rules:
        amount = copies * price(kind, 0)
        if amount:
            changes[level] = change(level, 0) + amount
    if not changes:
        return 0
    if len(changes) == 1:
        threshold, cost = next(iter(changes.items()))
        if not cost:
            return 0
        return cost * sum(s for _, a, s, _ in bookings if a >= threshold)

    # Bound the array by actual input length even with far apart signed keys.
    if len(bookings) >= 4 * len(changes):
        low, high = min(changes), max(changes)
        width = high - low + 1
        if 4 * width <= len(bookings):
            bins = [0] * width
            above = 0
            for _, a, s, _ in bookings:
                if a >= high:
                    above += s
                elif a >= low:
                    bins[high - a] += s
            bins[0] = above
            eligible = list(accumulate(bins))
            return sum(cost * eligible[high - t] for t, cost in changes.items())

    demand = {}
    lookup = demand.get
    for _, a, s, _ in bookings:
        demand[a] = lookup(a, 0) + s

    # Index the smaller set of distinct keys. Include ties in either direction.
    if len(demand) < len(changes):
        keys = sorted(demand)
        suffix = list(accumulate(map(demand.__getitem__, reversed(keys)), initial=0))
        suffix.reverse()
        return sum(cost * suffix[bisect_left(keys, t)] for t, cost in changes.items())

    keys = sorted(changes)
    prefix = list(accumulate(map(changes.__getitem__, keys), initial=0))
    return sum(s * prefix[bisect_right(keys, a)] for a, s in demand.items())
