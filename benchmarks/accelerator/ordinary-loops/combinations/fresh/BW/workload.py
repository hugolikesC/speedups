"""Estimate the electricity bill in cents for a produce cold room.

One week of outdoor temperatures in degrees Celsius repeats for n days.
Fans use a fixed number of kWh each day. Refrigeration adds a fixed number
of kWh per degree above the room setpoint. The old price in cents per kWh
applies for the first change_day days, then the new price takes effect.
A single day uses the old price. An empty period costs zero.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    typical = rng.randint(1, 29)
    temperatures = [typical + rng.randint(-5, 5) for _ in range(7)]
    setpoint = rng.randint(1, 5)
    fan_kwh = rng.randint(8, 20)
    kwh_per_degree = rng.randint(1, 4)
    old_rate = rng.randint(15, 32)
    new_rate = old_rate + rng.choice((-3, -2, 1, 2, 3, 4))
    change_day = rng.randrange(1, n) if n > 1 else n
    return (n, temperatures, setpoint, fan_kwh, kwh_per_degree,
            change_day, old_rate, new_rate)


def total(n, temperatures, setpoint, fan_kwh, kwh_per_degree,
          change_day, old_rate, new_rate):
    period = len(temperatures)
    cents = 0
    for day in range(n):
        outside = temperatures[day % period]
        usage = fan_kwh + kwh_per_degree * max(0, outside - setpoint)
        rate = old_rate if day < change_day else new_rate
        cents += usage * rate
    return cents


def check(n, temperatures, setpoint, fan_kwh, kwh_per_degree,
          change_day, old_rate, new_rate):
    # Count how often each weekday falls under each price.
    period = len(temperatures)
    cents = 0
    for weekday, degrees in enumerate(temperatures):
        old_days = len(range(weekday, change_day, period))
        new_days = len(range(weekday, n, period)) - old_days
        kwh = fan_kwh
        if degrees > setpoint:
            kwh += (degrees - setpoint) * kwh_per_degree
        cents += kwh * (old_days * old_rate + new_days * new_rate)
    return cents
