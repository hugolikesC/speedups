"""Select a preferred weather report for each hour, district and product."""

from random import Random


HOURS = 4
DISTRICTS = 24
MODES = 3
SLOTS = HOURS * DISTRICTS * MODES


def project(row):
    """Return the bulletin slot shared by all stations for this product."""
    return (row[0] * DISTRICTS + row[1]) * MODES + row[2]


def special(rows, requests):
    """Fill a fresh directory backwards so the earliest row wins."""
    first = [-1] * SLOTS
    for i in range(len(rows) - 1, -1, -1):
        row = rows[i]
        first[(row[0] * DISTRICTS + row[1]) * MODES + row[2]] = i
    return tuple(first[k] if 0 <= k < SLOTS else -1 for k in requests)


def _priority(row):
    hour, district, mode, station, delay, count, value = row
    # Live readings favor prompt delivery. Summaries favor fuller records.
    return -hour, mode, 0 if mode == 0 else -count, delay, station


def _feed(draw, offline):
    rows = []
    base = [draw(320) - 60 for _ in range(DISTRICTS)]
    for hour in range(HOURS):
        for district in range(DISTRICTS):
            if hour == HOURS - 1 and district == offline:
                continue
            for site in range(4):
                station = 4 * district + site
                delay = draw(180)
                count = 8 + draw(5)
                center = base[district] + 4 * hour + site
                readings = [center + draw(13) - 6 for _ in range(count)]
                rows.append((hour, district, 0, station, delay, count, readings[-1]))
                if count >= 9:
                    mean = sum(readings) // count
                    rows.append((hour, district, 1, station, delay, count, mean))
                if count == 12:
                    rows.append((hour, district, 2, station, delay, count, max(readings)))
    rows.sort(key=_priority)
    return tuple(rows)


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    # A full bulletin uses the latest observations and the previous hour's
    # two summaries. The district queue reflects the order requested.
    offline = draw(DISTRICTS)
    rows = _feed(draw, offline)
    order = sorted(range(DISTRICTS), key=lambda _: random())
    bulletin = tuple((hour * DISTRICTS + d) * MODES + mode
                     for d in order for hour, mode in ((3, 0), (2, 1), (2, 2)))

    # A local desk refreshes just the live readings in the affected half.
    offline = draw(DISTRICTS)
    other = _feed(draw, offline)
    start = (offline // 12) * 12
    local = sorted(range(start, start + 12), key=lambda _: random())
    refresh = tuple((3 * DISTRICTS + d) * MODES for d in local)
    return {"ordinary": (rows, bulletin), "adverse": (other, refresh)}
