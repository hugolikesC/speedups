"""Sum relief loading quotes in cents for two staggered grain carts.

Both lines add the same number of sacks per minute. Each full rack
marks one completed trip. Consider each minute as a possible start
for relief work on the first line, quoting only when its cart has
completed fewer trips. A loader charges a callout plus a fee per metre
walked. The rack fills from the cart end in one-metre slots, with one
return walk to each sack's centre.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    sacks = rng.randint(2, 4)
    capacity = rng.randint(5, 8) * sacks - 1
    # The second shift starts about half a rack ahead of the first.
    first = rng.randint(0, capacity // 4)
    second = first + capacity // 2 + rng.randint(-1, 1)
    callout = rng.randint(80, 200)
    per_metre = rng.randint(1, 6)
    return n, sacks, capacity, first, second, callout, per_metre


def total(minutes, sacks, capacity, first, second, callout, per_metre):
    cents = 0
    for minute in range(minutes):
        if (first + sacks * minute) // capacity < (second + sacks * minute) // capacity:
            # The first k return walks cover 1 + 3 + ... + (2k - 1) metres.
            cents += callout + per_metre * (
                first + sacks * minute - capacity * ((first + sacks * minute) // capacity)
            ) ** 2
    return cents


def check(minutes, sacks, capacity, first, second, callout, per_metre):
    first_trips = second_trips = 0
    cost = 0
    for _ in range(minutes):
        if first_trips < second_trips:
            cost += callout
            for slot in range(first):
                cost += (2 * slot + 1) * per_metre
        first += sacks
        second += sacks
        if first >= capacity:
            first -= capacity
            first_trips += 1
        if second >= capacity:
            second -= capacity
            second_trips += 1
    return cost
