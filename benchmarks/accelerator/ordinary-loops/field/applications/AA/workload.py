"""Count tickets sold for one performance per day at a venue.

Ticket requests repeat each week, with higher demand on weekends. Monday
is weekday zero. Each ticket uses one seat, and unmet demand expires that
day. The balcony opens or closes halfway through the run. For an odd
number of days the middle performance uses the new capacity.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    opening_weekday = rng.randrange(7)
    stalls = rng.randint(210, 350)
    balcony = rng.randint(45, 95)
    old_capacity, new_capacity = stalls, stalls + balcony
    if rng.randrange(2):
        old_capacity, new_capacity = new_capacity, old_capacity

    requests = [rng.randint(stalls // 2, stalls - 40) for _ in range(4)]
    requests.append(rng.randint(stalls - 35, stalls))  # Friday
    requests.append(rng.randint(stalls + 20, stalls + balcony + 50))
    requests.append(rng.randint(stalls + 1, stalls + balcony))
    return n, opening_weekday, requests, old_capacity, new_capacity


def total(days, opening_weekday, requests, old_capacity, new_capacity):
    change_day = days // 2
    sold = 0
    for day in range(days):
        capacity = old_capacity if day < change_day else new_capacity
        weekday = (opening_weekday + day) % 7
        sold += min(requests[weekday], capacity)
    return sold


def check(days, opening_weekday, requests, old_capacity, new_capacity):
    """Count performances of each weekday under each seating plan."""
    sold = 0
    for weekday, demand in enumerate(requests):
        first = (weekday - opening_weekday) % 7
        early = len(range(first, days // 2, 7))
        late = len(range(first, days, 7)) - early
        sold += early * min(demand, old_capacity) + late * min(demand, new_capacity)
    return sold
