"""Numeric previews for a regional dashboard of weather station cards."""

from random import Random


_MISSING = -9999


def compute(row):
    """Return the three display integers for one station and option selection."""
    temperature = row[4 + row[0]]
    wind = row[7 + row[1]]
    rain = row[9 + row[2]]
    if row[3]:
        if temperature != _MISSING:
            temperature = 320 + (temperature * 9 + 2) // 5
        if wind != _MISSING:
            wind = (wind * 625 + 1397) // 2794
        if rain != _MISSING:
            rain = (rain * 50 + 63) // 127
    elif wind != _MISSING:
        wind = (wind * 9 + 12) // 25
    return temperature, wind, rain


def special(rows, requests):
    """Render the ordered stream in a single pass."""
    answers = []
    emit = answers.append
    missing = _MISSING
    for row in rows:
        t = row[4 + row[0]]
        w = row[7 + row[1]]
        r = row[9 + row[2]]
        if row[3]:
            emit((missing if t == missing else (9 * t + 1602) // 5,
                  missing if w == missing else (625 * w + 1397) // 2794,
                  missing if r == missing else (50 * r + 63) // 127))
        else:
            emit((t, missing if w == missing else (9 * w + 12) // 25, r))
    return tuple(answers)


def _reports(sites, draw):
    # One observation time. Sites share the regional conditions.
    air = draw(320) - 70
    breeze = draw(80)
    wet = draw(10)
    reports = []
    for offset, exposure in sites:
        now = air + offset + draw(15) - 7
        mean = breeze + exposure + draw(15)
        hour = draw(90) if draw(10) < wet else 0
        day = hour + (draw(210) if hour or draw(3) == 0 else 0)
        readings = [now, now - draw(100), now + draw(80),
                    mean, mean + draw(90), hour, day]
        if draw(8) == 0:
            readings[draw(7)] = _MISSING
        reports.append(tuple(readings))
    return reports


def _refresh(readings, draw):
    # A new live reading can extend the observed temperature and gust extrema.
    now, low, high, mean, peak, hour, day = readings
    if now != _MISSING:
        now += draw(7) - 3
        if low != _MISSING:
            low = min(low, now)
        if high != _MISSING:
            high = max(high, now)
    if mean != _MISSING:
        mean = max(0, mean + draw(21) - 10)
        if peak != _MISSING:
            peak = max(peak, mean)
    return now, low, high, mean, peak, hour, day


def cases(seed):
    random = Random(seed).random

    def draw(limit):
        return int(random() * limit)

    sites = tuple((draw(101) - 50, draw(45)) for _ in range(16))
    live = _reports(sites, draw)
    archive = live.copy()
    options = [0, 0, 0, 0]
    ordinary = []
    adverse = []
    for step in range(18):
        if step:
            choice = draw(4)
            if choice == 0:
                options[0] = (options[0] + 1 + draw(2)) % 3
            else:
                options[choice] ^= 1
            if draw(3) == 0:
                i = draw(len(sites))
                live[i] = _refresh(live[i], draw)
            archive = _reports(sites, draw)
        controls = tuple(options)
        ordinary.extend(controls + report for report in live)
        adverse.extend(controls + report for report in archive)
    return {"ordinary": (tuple(ordinary), ()), "adverse": (tuple(adverse), ())}
