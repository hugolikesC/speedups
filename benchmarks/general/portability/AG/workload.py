"""Route station observations to overlapping regional weather displays."""

from random import Random


# Bits are display groups numbered west to east. Tiers repeat every four groups.
_LIVE = 0x11
_FIVE = 0x22
_QUARTER = 0x44
_HOURLY = 0x88


def compute(row):
    """Return the disjoint masks for regular publication and early updates."""
    if not row[3]:
        return 0, 0
    minute = row[1]
    groups = row[2]
    if minute == 0:
        return groups, 0
    if minute % 15 == 0:
        return groups & (_LIVE | _FIVE | _QUARTER), 0

    regular = groups & (_LIVE | _FIVE) if minute % 5 == 0 else groups & _LIVE
    eligible = groups & (_FIVE | _QUARTER) & ~regular
    if not eligible or not row[6]:
        return regular, 0
    if (row[4] > 0) != (row[7] > 0):
        return regular, eligible
    if eligible & _FIVE and row[5] - row[8] >= 30:
        return regular, eligible & _FIVE
    return regular, 0


def special(rows, requests):
    # One pair of due and event-eligible groups per minute of the hour.
    slots = [(_LIVE, _FIVE | _QUARTER)] * 60
    slots[::5] = [(_LIVE | _FIVE, _QUARTER)] * 12
    slots[::15] = [(_LIVE | _FIVE | _QUARTER, 0)] * 4
    slots[0] = (_LIVE | _FIVE | _QUARTER | _HOURLY, 0)

    results = []
    append = results.append
    for _, minute, groups, valid, rain, gust, prior_valid, prior_rain, prior_gust in rows:
        if not valid:
            append((0, 0))
            continue
        due, event = slots[minute]
        early = groups & event if prior_valid else 0
        if early and (rain > 0) == (prior_rain > 0):
            early = early & _FIVE if gust - prior_gust >= 30 else 0
        append((groups & due, early))
    return tuple(results)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    coverage = []
    for station in range(10):
        west = station * 7 // 10
        mask = 3 << west
        if west > 0 and pick(2):
            mask |= 1 << (west - 1)
        if west < 6 and pick(2):
            mask |= 1 << (west + 2)
        coverage.append(mask)

    def hour(showers):
        previous = [(1, pick(2), 40 + pick(80)) for _ in coverage]
        rows = []
        for minute in range(60):
            for station, groups in enumerate(coverage):
                old_valid, old_rain, old_gust = previous[station]
                wet = old_rain > 0
                if pick(4 if showers else 30) == 0:
                    wet = not wet
                rain = 1 + pick(4) if wet else 0
                if showers:
                    gust = 50 + pick(190)
                else:
                    gust = 40 + 4 * station + pick(20)
                    if pick(32) == 0:
                        gust += 40
                valid = int(pick(100) != 0)
                rows.append((station, minute, groups, valid, rain, gust,
                             old_valid, old_rain, old_gust))
                previous[station] = (valid, rain, gust)
        if showers:
            # Buffered station reports arrive out of observation order.
            for i in range(len(rows) - 1, 0, -1):
                j = pick(i + 1)
                rows[i], rows[j] = rows[j], rows[i]
        return tuple(rows), ()

    return {'ordinary': hour(False), 'adverse': hour(True)}
