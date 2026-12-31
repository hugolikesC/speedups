"""Total tolls in cents for a recurring freight schedule."""

from itertools import accumulate


def solve(data):
    legs = data["legs"]
    days = data["days"]

    # Every route and card occurs at least once, with IDs starting at zero.
    distance = [0] * len(legs)
    for route, _, km, passes in legs:
        distance[route] += km * passes

    daytime = [0] * len(days)
    overnight = [0] * len(days)
    for card, _, day_waves, night_waves in days:
        daytime[card] += day_waves
        overnight[card] += night_waves

    # Thresholds are exact multiples of 500 kg. The last possible truck
    # weighs 44,000 kg, so even its inclusive endpoint has a bucket.
    bins = 44_000 // 500 + 1
    day_steps = [0] * bins
    night_steps = [0] * bins
    for card, threshold, regular, night in data["bands"]:
        bucket = threshold // 500
        day_steps[bucket] += regular * daytime[card]
        night_steps[bucket] += night * overnight[card]

    day_rates = list(accumulate(day_steps))
    night_rates = list(accumulate(night_steps))
    cents = 0
    for route, weight, regular, night in data["loads"]:
        bucket = weight // 500
        cents += distance[route] * (regular * day_rates[bucket] + night * night_rates[bucket])
    return cents
