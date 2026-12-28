"""Synthetic parcel quotes while a shipper edits a dispatch form."""

from random import Random


_UNAVAILABLE = (-1, -1, -1)
_CUTOFF = (960, 960, 780)
_TRANSIT = ((2, 3, 4), (2, 3, 4), (1, 1, 2))


def _arrival(service, zone, day, minute):
    if day >= 5:
        wait = 7 - day
    elif minute >= _CUTOFF[service]:
        wait = 3 if day == 4 else 1
    else:
        wait = 0
    dispatch = (day + wait) % 7
    transit = _TRANSIT[service][zone]
    return wait + transit + 2 * ((dispatch + transit) // 5)


def compute(row):
    """Return freight cents, optional fees in cents and calendar days to arrival."""
    service = row[0]
    mass = row[2]
    if service == 0:
        if mass > 10000 or row[3] > 60 or row[4] > 40 or row[5] > 30:
            return _UNAVAILABLE
        small = mass <= 2000 and row[3] <= 40 and row[4] <= 30 and row[5] <= 10
        zone = row[1]
        freight = (350 if small else 500) + 75 * zone
        fees = 0
    else:
        zone = row[1]
        volume = row[3] * row[4] * row[5]
        units = (max(5 * mass, volume) + 2499) // 2500
        if service == 1:
            freight = 400 + 95 * zone + 40 * units
        else:
            freight = 800 + 160 * zone + 75 * units
        fees = 150 if row[8] else 0
    if row[9]:
        fees += max(50, (row[10] + 99) // 100)
    return freight, fees, _arrival(service, zone, row[6], row[7])


def special(rows, requests):
    """Keep just the most recent parcel's size band and billable weight."""
    last = None
    out = []
    append = out.append
    for row in rows:
        parcel = row[2:6]
        if parcel != last:
            grams, a, b, c = parcel
            units = (max(5 * grams, a * b * c) + 2499) // 2500
            if grams > 10000 or a > 60 or b > 40 or c > 30:
                locker = -1
            elif grams <= 2000 and a <= 40 and b <= 30 and c <= 10:
                locker = 350
            else:
                locker = 500
            last = parcel
        service, zone = row[0], row[1]
        if service == 0:
            if locker < 0:
                append(_UNAVAILABLE)
                continue
            freight = locker + 75 * zone
            fees = 0
        else:
            freight = (400 + 95 * zone + 40 * units if service == 1
                       else 800 + 160 * zone + 75 * units)
            fees = 150 * row[8]
        if row[9]:
            fees += max(50, (row[10] + 99) // 100)
        append((freight, fees, _arrival(service, zone, row[6], row[7])))
    return tuple(out)


def cases(seed):
    draw = Random(seed).random

    def pick(limit):
        return int(draw() * limit)

    def draft():
        sides = sorted((12 + pick(55), 8 + pick(34), 3 + pick(30)), reverse=True)
        return [1, pick(3), 100 + pick(12000), *sides, pick(7),
                480 + 15 * pick(48), 0, 0, 500 + pick(29500)]

    ordinary = []
    for _ in range(36):
        row = draft()
        ordinary.append(tuple(row))
        for _ in range(4 + pick(5)):
            edit = pick(8)
            if edit < 3:
                row[0] = (row[0] + 1 + pick(2)) % 3
            elif edit == 3 and row[0] != 0:
                row[8] ^= 1
            elif edit == 4:
                row[9] ^= 1
            elif edit == 5:
                row[6] = (row[6] + 1) % 7
            elif edit == 6:
                carry, row[7] = divmod(row[7] + 30, 1440)
                row[6] = (row[6] + carry) % 7
            else:
                row[2] += 10 + pick(241)
            ordinary.append(tuple(row))

    # Bulk entry gives each parcel a single preview with its own options.
    adverse = []
    for _ in range(len(ordinary)):
        row = draft()
        row[0], row[8], row[9] = pick(3), pick(2), pick(2)
        adverse.append(tuple(row))
    return {"ordinary": (tuple(ordinary), ()), "adverse": (tuple(adverse), ())}
