"""Prepare daily weather panels for district departments from station archives."""

from random import Random


def compute(row):
    """Return the display unit, reporting hours and two rounded readings."""
    measure = row[3]
    unit = 6 if measure == 3 else 2 * measure + row[4]
    start = 5 + 3 * measure
    hours = row[start]
    if not hours:
        return unit, 0, 0, 0

    first = row[start + 1]
    second = row[start + 2]
    # Round each displayed value once. Halfway cases go towards +infinity.
    if unit == 1:  # hundredths Celsius to tenths Fahrenheit
        return (1, hours, 320 + (9 * first + 25) // 50,
                320 + (9 * second + 25) // 50)
    if unit == 3:  # hundredths of a millimetre to hundredths of an inch
        return 3, hours, (5 * first + 63) // 127, (5 * second + 63) // 127
    if unit == 5:  # centimetres per second to tenths of a mile per hour
        return (5, hours, (625 * first + 1397) // 2794,
                (625 * second + 1397) // 2794)
    return unit, hours, (first + 5) // 10, (second + 5) // 10


def special(rows, requests):
    """Scan in order, selecting field offsets and units from the fixed schema."""
    # Each entry gives the three field indices and the output unit.
    layouts = (((5, 6, 7, 0), (8, 9, 10, 2), (11, 12, 13, 4), (14, 15, 16, 6)),
               ((5, 6, 7, 1), (8, 9, 10, 3), (11, 12, 13, 5), (14, 15, 16, 6)))
    result = []
    emit = result.append
    for row in rows:
        h, i, j, unit = layouts[row[4]][row[3]]
        hours = row[h]
        if not hours:
            emit((unit, 0, 0, 0))
            continue
        a, b = row[i], row[j]
        if (unit & 1) == 0:
            emit((unit, hours, (a + 5) // 10, (b + 5) // 10))
        elif unit == 1:
            # Fold the Fahrenheit offset and rounding into one numerator.
            emit((1, hours, (a * 9 + 16025) // 50, (b * 9 + 16025) // 50))
        elif unit == 3:
            emit((3, hours, (a * 5 + 63) // 127, (b * 5 + 63) // 127))
        else:
            emit((5, hours, (a * 625 + 1397) // 2794, (b * 625 + 1397) // 2794))
    return tuple(result)


def cases(seed):
    """Generate a daily overview and a four-day local history for each office."""
    draw = Random(seed).random

    def pick(limit):
        return int(draw() * limit)

    def channel(a, b):
        # A sensor may have reported for only part of the day.
        coverage = pick(40)
        if coverage == 0:
            return 0, -32768, -32768
        return (18 + pick(6) if coverage < 6 else 24), a, b

    def observations(centre):
        low, high = centre - pick(900), centre + pick(1100)
        peak_rain = 1 + pick(900) if pick(3) == 0 else 0
        total_rain = peak_rain + pick(3 * peak_rain + 1)
        mean_wind = 30 + pick(850)
        gust = mean_wind + pick(1250)
        dry = 150 + pick(500)
        humid = dry + pick(1001 - dry)
        return (channel(low, high) + channel(peak_rain, total_rain)
                + channel(mean_wind, gust) + channel(dry, humid))

    overview = []
    history = []
    for region in range(6):
        regional_temp = pick(3001) - 500
        reference = observations(regional_temp)
        for office in range(12):
            dept = 12 * region + office
            station = 100 + dept
            system = int(pick(3) == 0)
            local_temp = regional_temp + pick(601) - 300
            days = tuple(observations(local_temp + pick(501) - 250)
                         for _ in range(4))

            # Three local panels and a comparison with the regional station.
            omit = pick(4)
            for measure in range(4):
                if measure != omit:
                    overview.append((dept, station, 3, measure, system) + days[3])
            overview.append((dept, 200 + region, 3, 0, system) + reference)

            # The local history page devotes all four panels to one measure.
            measure = pick(4)
            for day, readings in enumerate(days):
                history.append((dept, station, day, measure, system) + readings)
    return {"ordinary": (tuple(overview), ()), "adverse": (tuple(history), ())}
