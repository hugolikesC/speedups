"""Locate the earliest departure board entry matching a stop and a posted fare."""

from random import Random


def project(row):
    """Return the stop code followed by four decimal digits of net cents."""
    return row[1]*10000 + row[3] + row[4] - row[5]


def special(rows, requests):
    """Index this batch once. Keep the first position even when prices repeat."""
    first = {}
    remember = first.setdefault
    for i, (_, stop, _, fare, supplement, credit) in enumerate(rows):
        remember(stop*10000 + fare + supplement - credit, i)
    get = first.get
    return tuple(get(wanted, -1) for wanted in requests)


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random()*n)

    def shuffled(items):
        data = list(items)
        for i in range(len(data)-1, 0, -1):
            j = pick(i+1)
            data[i], data[j] = data[j], data[i]
        return tuple(data)

    # Sixteen fictional stops on four local lines. Each has a fare band and
    # a scheduled offset within the quarter hour.
    origin = 100 + pick(800)
    stops = tuple((origin+i, 21+i//4, 200+50*pick(5), 2+pick(11))
                  for i in range(16))
    precinct = shuffled(stops)[:12]
    express = (135, 210, 280)

    # Audit requests come from fare notices, independently of the board log.
    daily = []
    for i, (stop, _, fare, _) in enumerate(stops):
        daily.extend((stop*10000 + fare, stop*10000 + fare + (65 if pick(2) else -40)))
        if i % 4 == 0:
            daily.append(stop*10000 + fare + 90)  # superseded commuter notice
    daily.extend(stop*10000 + fare for stop, _, fare, _ in stops[::4])

    evening = []
    for stop, _, fare, _ in precinct:
        evening.extend(stop*10000 + fare + fee for fee in express)
        evening.append(stop*10000 + fare + express[pick(3)] - 35)
        evening.append(stop*10000 + fare + 350)  # cancelled fourth shuttle
    for stop, _, fare, _ in precinct[:4]:
        evening.extend((stop*10000 + fare, stop*10000 + fare + express[0]))

    local = []
    for slot in range(6*60, 22*60, 15):
        peak = 7*60 <= slot < 9*60 or 16*60 <= slot < 18*60
        credit = 40 if 11*60 <= slot < 14*60 else 0
        for stop, line, fare, offset in stops:
            minute = slot + offset + pick(5) - 2
            local.append((minute, stop, line, fare, 65 if peak else 0, credit))

    # After a large event, a departure every two minutes at each nearby stop.
    extra = []
    for stop, _, fare, _ in precinct:
        parity, first = pick(2), pick(3)
        for trip in range(30):
            minute = 22*60 + 2*trip + parity
            route = (first+trip) % 3
            credit = 35 if minute >= 22*60 + 30 else 0
            extra.append((minute, stop, 80+route, fare, express[route], credit))

    day = tuple(sorted(local))
    night = day + tuple(sorted(extra))
    return {"ordinary": (day, shuffled(daily)),
            "adverse": (night, shuffled(evening))}
