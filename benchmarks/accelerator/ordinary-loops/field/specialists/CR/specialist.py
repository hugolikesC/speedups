"""Count excess litres directly on the meter scale.

Each day's last covered reading is the opening reading plus the allowance.
A decrease moves that day's opening to zero. Keeping the previous reading
in a local variable lets one iterator process the days without making pairs.
"""


def total(readings, allowance):
    meter = iter(readings)
    previous = next(meter, 0)
    excess = 0
    for reading in meter:
        limit = allowance if reading < previous else previous + allowance
        if reading > limit:
            excess += reading - limit
        previous = reading
    return excess
