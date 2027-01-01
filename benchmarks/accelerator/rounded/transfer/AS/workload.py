"""Weighted observation age on an hourly solar irradiance dashboard.

The logger sleeps for whole minutes, then takes several seconds to finish
a reading. Each hourly report sees only completed observations. Compare
schedules by adding the age in seconds of the newest reading at each report,
with quadratic weights giving more influence to recent reports.
"""

from random import Random


def generate(seed, n):
    draw = Random(seed).randint
    seconds = 3600
    interval = 60 * draw(20, 29) + draw(7, 19)
    initial_age = draw(0, interval - 1)
    prior_hours = draw(1, 10)

    # The fractional observation rate is strictly between two and three
    # per hour. At hour x the logger has completed y further readings.
    # Expand (seconds*x + initial_age - interval*y) * (x + prior_hours)^2.
    h = prior_hours
    c = (
        initial_age * h * h,
        seconds * h * h + 2 * initial_age * h,
        -interval * h * h,
        2 * seconds * h + initial_age,
        -2 * interval * h,
        0,
        seconds,
        -interval,
        0,
        0,
    )
    return n, seconds, initial_age, interval, c


def direct(n, a, b, d, c):
    prior_hours = -c[4] // (2 * d)
    total = 0
    for hour in range(n):
        now = a * hour
        completed = (now + b) // d
        latest = -b + completed * d
        weight = (prior_hours + hour) ** 2
        total += (now - latest) * weight
    return total
