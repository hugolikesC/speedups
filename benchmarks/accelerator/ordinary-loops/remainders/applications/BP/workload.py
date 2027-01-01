"""Calculate the electricity bill in cents for a cold store's ice maker.

The machine runs for one hour at fixed intervals and uses the same number
of kilowatt-hours each time. The lower rate starts each evening and lasts
through the night. The offset measures hours from that evening's rate
change to the first run, so an earlier start gives a negative offset.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    spacing = rng.randint(3, 6)
    first_hour = rng.randrange(24)
    night_start = rng.randint(20, 23)
    offset = first_hour - night_start
    cheap_hours = rng.randint(6, 10)
    kwh = rng.randint(2, 8)
    night_rate = rng.randint(6, 12)
    day_rate = rng.randint(15, 24)
    return n, spacing, offset, cheap_hours, kwh, night_rate, day_rate


def total(n, spacing, offset, cheap_hours, kwh, night_rate, day_rate):
    total = 0
    for i in range(n):
        if (spacing * i + offset) % 24 < cheap_hours:
            total += kwh * night_rate
        else:
            total += kwh * day_rate
    return total


def check(n, spacing, offset, cheap_hours, kwh, night_rate, day_rate):
    # Advance a clock whose hour zero is the start of the cheaper rate.
    hour = offset - 24 * (offset // 24)
    discounted = 0
    for _ in range(n):
        if hour < cheap_hours:
            discounted += 1
        hour += spacing
        if hour >= 24:
            hour -= 24

    full_bill = n * kwh * day_rate
    savings = discounted * kwh * (day_rate - night_rate)
    return full_bill - savings
