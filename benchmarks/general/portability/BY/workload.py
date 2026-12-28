"""Complete regional station status pages in station-code order."""

from random import Random


MISSING = -9999
STALE_AFTER = 15


def compute(row):
    """Return station, status, report age, temperature, wind and hourly rain."""
    station = row[0]
    age = row[1] - row[2]
    if age >= STALE_AFTER:
        return station, 2, age, MISSING, MISSING, MISSING

    valid = row[3]
    status = 0
    temperature = wind = rain = MISSING
    if valid & 1:
        c = row[4]
        temperature = (c + 5) // 10 if c >= 0 else -((5 - c) // 10)
    else:
        status = 1
    if valid & 2:
        wind = (row[5] * 36 + 50) // 100
    else:
        status = 1
    if valid & 4:
        before = row[6]
        after = row[7]
        if after >= before:
            rain = 2 * (after - before)
        else:
            status = 1
    else:
        status = 1
    return station, status, age, temperature, wind, rain


def special(rows, requests):
    """Export all pages in one pass, with a direct path for complete reports."""
    result = []
    append = result.append
    for station, page, report, valid, c, speed, before, after in rows:
        age = page - report
        if age >= STALE_AFTER:
            append((station, 2, age, MISSING, MISSING, MISSING))
            continue
        temp = (c + 4) // 10 if c < 0 else (c + 5) // 10
        wind = (9 * speed + 12) // 25
        if valid == 7 and after >= before:
            append((station, 0, age, temp, wind, 2 * (after - before)))
        else:
            rain = 2 * (after - before) if valid & 4 and after >= before else MISSING
            append((station, 1, age, temp if valid & 1 else MISSING,
                    wind if valid & 2 else MISSING, rain))
    return tuple(result)


def _pages(draw, storm):
    def pick(n):
        return int(draw() * n)

    pages = [[] for _ in range(20)]
    silent = pick(24)
    reboot = (silent + 1 + pick(23)) % 24
    reset_minute = 95 + pick(5)
    cadence = 1 if storm else 5
    for i in range(24):
        phase = pick(cadence)
        c = pick(2501) - 500
        speed = 900 + pick(1101) if storm else pick(601)
        tips = 100 + pick(900)
        history = []
        for minute in range(110):
            c += pick(17) - 8 if storm else pick(5) - 2
            speed = max(0, speed + (pick(501) - 250 if storm else pick(81) - 40))
            if i == reboot and minute == reset_minute:
                tips = 0
            if pick(100) < (45 if storm else 3):
                tips += 1
            history.append(tips)

            if minute < 60:
                continue
            outage = i == silent and 82 <= minute < 103
            if minute % cadence == phase and not outage:
                valid = 7
                if pick(100) < (20 if storm else 4):
                    valid ^= 1 << pick(3)
                latest = (minute, valid, c, speed, history[minute - 60], tips)
            if minute >= 90:
                pages[minute - 90].append((101 + i, minute, *latest))
    return tuple(row for page in pages for row in page), ()


def cases(seed):
    draw = Random(seed).random
    return {"ordinary": _pages(draw, False), "adverse": _pages(draw, True)}
