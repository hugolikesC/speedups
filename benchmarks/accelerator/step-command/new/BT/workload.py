"""Progress and archived totals for a repeating dryer log."""

from itertools import cycle, islice


def _entry(minutes, grams, watt_hours, closing):
    # The first three counters belong to the open load. A closing entry
    # posts the entire load, including the last interval, to the archive.
    if closing:
        zero = (0, 0, 0, 0, 0, 0, 0, 0)
        return (
            zero, zero, zero,
            (0, 0, 0, 1, 0, 0, 0, 1),
            (1, 0, 0, 0, 1, 0, 0, minutes),
            (0, 1, 0, 0, 0, 1, 0, grams),
            (0, 0, 1, 0, 0, 0, 1, watt_hours),
        )
    return (
        (1, 0, 0, 0, 0, 0, 0, minutes),
        (0, 1, 0, 0, 0, 0, 0, grams),
        (0, 0, 1, 0, 0, 0, 0, watt_hours),
        (0, 0, 0, 1, 0, 0, 0, 0),
        (0, 0, 0, 0, 1, 0, 0, 0),
        (0, 0, 0, 0, 0, 1, 0, 0),
        (0, 0, 0, 0, 0, 0, 1, 0),
    )


def generate(seed, ticks):
    # Select the handover point, load profile and prior log length.
    seed, first = divmod(seed, 5)
    seed, moisture = divmod(seed, 8)
    seed, heat = divmod(seed, 4)
    seed, extra = divmod(seed, 4)
    _, previous = divmod(seed, 24)
    loads = 1 + previous
    # Minutes, grams of condensate per minute and watt-hours per minute.
    program = (
        (5, 8 + moisture, 24 + heat),
        (10 + extra, 31 + 2 * moisture, 26 + heat),
        (12 + extra, 25 + moisture, 22 + heat),
        (8, 12 + moisture, 15 + heat),
        (4, 2, 2),
    )
    readings = tuple((m, m * water, m * power) for m, water, power in program)
    open_load = tuple(sum(row[j] for row in readings[:first]) for j in range(3))
    archive = tuple(loads * sum(row[j] for row in readings) for j in range(3))
    steps = tuple(_entry(*row, closing=i == 4) for i, row in enumerate(readings))
    state = open_load + (loads,) + archive
    return state, steps[first:] + steps[:first], ticks


def direct(state, schedule, ticks):
    minutes, grams, energy, loads, logged_min, logged_g, logged_wh = state
    for step in islice(cycle(schedule), ticks):
        if step[3][7]:
            logged_min += minutes + step[4][7]
            logged_g += grams + step[5][7]
            logged_wh += energy + step[6][7]
            loads += 1
            minutes = grams = energy = 0
        else:
            minutes += step[0][7]
            grams += step[1][7]
            energy += step[2][7]
    return minutes, grams, energy, loads, logged_min, logged_g, logged_wh
