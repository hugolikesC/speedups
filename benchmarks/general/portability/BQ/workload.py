"""Complete departure and fare pages for inbound bus stops."""

from random import Random


def compute(row):
    route, stop = row[0], row[1]
    if row[5]:
        return route, stop, 3, -1, -1, -1

    now = row[2]
    scheduled, delay = row[6], row[7]
    other, late = row[8], row[9]
    due = scheduled + delay
    alternative = other + late
    if late >= 0 and alternative >= now and (
            delay < 0 or due < now or alternative < due):
        scheduled, delay, due = other, late, alternative
    elif delay < 0 or due < now:
        return route, stop, 2, -1, -1, -1

    fare = 225 + 50 * row[3] + 75 * row[4]
    if 420 <= scheduled < 540 or 960 <= scheduled < 1080:
        fare += 40
    reduced = 5 * ((fare + 9) // 10)
    return route, stop, 1 if delay >= 5 else 0, due - now, fare, reduced


def special(rows, requests):
    """Build the fare chart once for this export and process each feed row."""
    chart = []
    for peak in (0, 40):
        for premium in (0, 75):
            for crossing in (0, 50, 100, 150):
                price = 225 + crossing + premium + peak
                chart.append((price, (price + 9) // 10 * 5))

    output = []
    for route, stop, now, zones, express, closed, a, da, b, db in rows:
        if closed:
            output.append((route, stop, 3, -1, -1, -1))
            continue
        first = a + da
        second = b + db
        second_ok = db >= 0 and second >= now
        if da >= 0 and first >= now and (not second_ok or first <= second):
            when, status, wait = a, int(da >= 5), first - now
        elif second_ok:
            when, status, wait = b, int(db >= 5), second - now
        else:
            output.append((route, stop, 2, -1, -1, -1))
            continue
        index = zones + express * 4
        if 420 <= when < 540 or 960 <= when < 1080:
            index += 8
        adult, reduced = chart[index]
        output.append((route, stop, status, wait, adult, reduced))
    return tuple(output)


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    start = 402 + pick(7)
    network = []
    for line in range(6):
        route = 10 + 2 * line + pick(2)
        interval = 8 + pick(7)
        origin = 330 + pick(interval)
        offset = 0
        stops = []
        for position in range(8):
            stop = route * 100 + position + 1
            stops.append((stop, offset, (7 - position) // 2))
            offset += 2 + pick(3)
        network.append((route, int(line >= 4), origin, interval, stops))

    def export(disrupted):
        # One report per vehicle, consistent across stops and successive pages.
        feed = []
        works = pick(len(network))
        for line, (route, express, origin, interval, stops) in enumerate(network):
            delays = []
            for _ in range((start + 33 - origin) // interval + 2):
                if disrupted:
                    delay = -1 if pick(5) == 0 else pick(26)
                elif pick(32) == 0:
                    delay = -1
                else:
                    delay = pick(5) + (5 if pick(10) == 0 else 0)
                delays.append(delay)
            blocked = pick(8) if disrupted or line == works else -1
            feed.append((route, express, origin, interval, stops, delays, blocked))

        rows = []
        for page in range(12):
            now = start + 3 * page
            for route, express, origin, interval, stops, delays, blocked in feed:
                for position, (stop, offset, zones) in enumerate(stops):
                    # Keep the most recent scheduled slot and its successor.
                    base = origin + offset
                    trip = (now - base) // interval
                    first = base + trip * interval
                    closed = int(position == blocked and 2 <= page < 9)
                    rows.append((route, stop, now, zones, express, closed,
                                 first, delays[trip], first + interval, delays[trip + 1]))
        return tuple(rows), ()

    return {"ordinary": export(False), "adverse": export(True)}
