"""Price a sequence of test batches routed between workstations.

Batch k contains k parts, starting at one. The first batch goes to start.
At station s each part costs price[s] cents to test, and the next batch
goes to route[s]. Both tables use the same zero-based station numbers.
The result is the total charge in cents for the first n batches.
"""

import random


def generate(seed, n):
    rng = random.Random(seed)
    count = rng.randint(8, 24)
    path = list(range(count))
    rng.shuffle(path)
    route = [0] * count
    for source, target in zip(path, path[1:]):
        route[source] = target
    route[path[-1]] = rng.choice(path)
    price = [rng.randint(2, 45) for _ in path]
    return n, path[0], route, price


def total(n, start, route, price):
    """Visit each station at most twice, including any partial final lap."""
    seen = [None] * len(route)
    station = start
    done = rate_sum = cost = 0
    while done < n and seen[station] is None:
        seen[station] = done, rate_sum, cost
        done += 1
        rate = price[station]
        rate_sum += rate
        cost += done * rate
        station = route[station]

    if done == n:
        return cost

    # One lap has already been charged. Each later lap adds 'period'
    # parts at every station, so successive lap costs rise by 'increase'.
    first, prior_rates, prior_cost = seen[station]
    period = done - first
    laps = (n - done) // period
    increase = period * (rate_sum - prior_rates)
    cost += laps * (cost - prior_cost) + increase * laps * (laps + 1) // 2

    # Whole laps return to the same station. Resume with the new batch size.
    for size in range(done + laps * period + 1, n + 1):
        cost += size * price[station]
        station = route[station]
    return cost


def check(n, start, route, price):
    station = start
    cents = 0
    for size in range(1, n + 1):
        cents += size * price[station]
        station = route[station]
    return cents
