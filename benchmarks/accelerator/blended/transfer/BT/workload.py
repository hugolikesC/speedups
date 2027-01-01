"""Squared clock differences in a synthetic conveyor sensor study.

A mark passes a sensor every 1,000 reference clock ticks. The sensor clock
loses one or two ticks over d marks. The clocks agree at a calibration mark
near the middle of the run. We round the sensor reading down to whole ticks
and subtract the reference reading. A negative difference means a lag.

The study gives extra weight to the steady-speed part of the run and to
readings that lag beyond a tolerance. Some trials also give extra weight
to readings that lead beyond a separate tolerance. Ties stay in tolerance.
The score is the weighted sum of squared differences, in ticks squared.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    a = -rng.randint(1, 2)
    d = rng.randrange(9, 24, 2)
    calibration = n * rng.randint(38, 48) // 100
    # Subtracting the integral reference ticks leaves floor(a*(x-calibration)/d).
    # The initial numerator never exceeds 96 percent of n.
    b = -a * calibration

    first = n * rng.randint(8, 20) // 100
    last = n * rng.randint(72, 90) // 100
    # Both endpoints of the steady-speed window count.
    phase = ("if", "x", "<=", 1, -first-last, first*last, rng.randint(2, 5), 1)

    normal = 1
    if rng.randrange(2):
        lead = rng.randint(1, 4)
        normal = ("if", "y", ">", 0, 1, -lead, rng.randint(2, 4), normal)
    lag = rng.randint(1, 3)
    severity = ("if", "y", "<", 0, 1, lag, rng.randint(5, 8), normal)
    score = ("*", ("*", phase, severity), ("*", "y", "y"))
    return n, a, b, d, score


def direct(n, a, b, d, expr):
    """Accumulate tick differences one mark at a time."""
    _, (_, phase, severity), _ = expr
    _, _, _, _, linear, product, steady, edge = phase
    span = isqrt(linear*linear - 4*product)
    first = (-linear - span) // 2
    last = first + span
    _, _, _, _, _, lag, lag_weight, other = severity
    lower = -lag
    if type(other) is tuple:
        _, _, _, _, _, negative_lead, lead_weight, normal = other
        lead = -negative_lead
    else:
        lead = None
        normal = lead_weight = other

    numerator = b
    total = 0
    for mark in range(n):
        error = numerator // d
        numerator += a
        if error < lower:
            weight = lag_weight
        elif lead is not None and error > lead:
            weight = lead_weight
        else:
            weight = normal
        phase_weight = steady if first <= mark <= last else edge
        total += phase_weight * weight * error * error
    return total
