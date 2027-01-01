"""Budget a courier's weekly fuel as the route's payload grows.

The courier switches from a car to a van when the load reaches the
car's dispatch limit. Each vehicle has a weekly base cost and a charge
per gram of payload. Costs use hundredths of a cent so the courier can
round once for the whole budget.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    first_g = rng.randint(60_000, 110_000)
    # Cap weekly growth for short forecasts and spread roughly a tonne
    # of extra payload over longer ones.
    growth_budget = rng.randint(650_000, 1_000_000)
    weekly_cap = rng.randint(4_000, 12_000)
    gain_g = max(1, min(weekly_cap, growth_budget // max(1, n - 1)))
    # The dispatch limit can fall between the two weekly loads.
    car_weeks = (n * rng.randint(35, 65) + 50) // 100
    van_at_g = first_g + car_weeks * gain_g - rng.randrange(gain_g)
    car_base = 100 * rng.randint(3_200, 4_700)
    van_base = 100 * rng.randint(5_100, 6_500)
    car_rate = rng.randint(1, 2)
    van_rate = car_rate + 1
    return n, first_g, gain_g, van_at_g, car_base, car_rate, van_base, van_rate


def total(n, first_g, gain_g, van_at_g, car_base, car_rate, van_base, van_rate):
    cost = 0
    for week in range(n):
        if first_g + week * gain_g >= van_at_g:
            cost += van_base + van_rate * (first_g + week * gain_g)
        else:
            cost += car_base + car_rate * (first_g + week * gain_g)
    return cost


def check(n, first_g, gain_g, van_at_g, car_base, car_rate, van_base, van_rate):
    # The first week at or above the limit belongs to the van.
    first_van = (van_at_g - first_g + gain_g - 1) // gain_g
    car_weeks = min(n, max(0, first_van))
    van_weeks = n - car_weeks
    # Sum each run's payload from its first and last terms.
    car_grams = car_weeks * (2 * first_g + (car_weeks - 1) * gain_g) // 2
    last_g = first_g + (n - 1) * gain_g
    van_grams = van_weeks * (2 * last_g - (van_weeks - 1) * gain_g) // 2
    return (car_weeks * car_base + car_grams * car_rate
            + van_weeks * van_base + van_grams * van_rate)
