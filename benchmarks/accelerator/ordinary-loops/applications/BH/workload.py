"""Estimate loading time for a run of fencing jobs.

The panels must cover the sites without exceeding the length the crew
can transport, measured in centimetres. Each panel count starts at zero.
Summing crew-seconds over feasible orders gives the numerator of the mean
loading time when the dispatcher gives each feasible mix equal weight.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    short_cm = rng.choice((120, 150, 180))
    long_cm = rng.choice((200, 225, 240, 250))

    # Plan around a half-stock order and allow room for spare panels.
    planned_cm = max(short_cm, (n // 2) * short_cm + (h // 2) * long_cm)
    capacity_cm = min(10**15, planned_cm * rng.randint(102, 109) // 100)
    required_cm = capacity_cm * rng.randint(81, 89) // 100

    setup_s = rng.randint(90, 180)
    short_s = rng.randint(12, 22)
    long_s = short_s + rng.randint(6, 15)
    return (n, h, short_cm, long_cm, required_cm, capacity_cm,
            setup_s, short_s, long_s)


def total(short_choices, long_choices, short_cm, long_cm, required_cm,
          capacity_cm, setup_s, short_s, long_s):
    seconds = 0
    for short_count in range(short_choices):
        for long_count in range(long_choices):
            if (short_count * short_cm + long_count * long_cm >= required_cm
                    and short_count * short_cm + long_count * long_cm <= capacity_cm):
                seconds += setup_s + short_count * short_s + long_count * long_s
    return seconds


def check(short_choices, long_choices, short_cm, long_cm, required_cm,
          capacity_cm, setup_s, short_s, long_s):
    # Fix the long panels and sum the consecutive admissible short counts.
    seconds = 0
    for long_count in range(long_choices):
        covered_cm = long_count * long_cm
        first = max(0, (required_cm - covered_cm + short_cm - 1) // short_cm)
        last = min(short_choices - 1, (capacity_cm - covered_cm) // short_cm)
        if first <= last:
            orders = last - first + 1
            short_panels = orders * (first + last) // 2
            seconds += orders * (setup_s + long_count * long_s)
            seconds += short_panels * short_s
    return seconds
