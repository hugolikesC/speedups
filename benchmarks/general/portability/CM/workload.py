"""Live journey and fare previews for a local and limited-stop rail line."""

from random import Random


def compute(row):
    origin, destination, minute = row[0], row[1], row[2]
    if origin == destination:
        return 0, 0, 0, minute, 0, 0

    distance = abs(destination - origin)
    if row[4] and origin % 3 == 0 and destination % 3 == 0:
        service = 2
        intermediate = distance // 3 - 1
    else:
        service = 1
        intermediate = distance - 1
    duration = 2 * distance + intermediate
    zones = 1 + abs(destination // 5 - origin // 5)

    card = row[6]
    if card:
        tap = row[8]
        if tap >= 0 and minute - tap < 90:
            return service, intermediate, duration, minute + duration, zones, 0

    fare = 200 + 60 * (zones - 1)
    if row[3] < 5 and (420 <= minute < 540 or 960 <= minute < 1080):
        fare += 40
    reduced = row[5]
    if reduced:
        fare //= 2
    if card:
        fare = min(fare, (420 if reduced else 840) - row[7])
    return service, intermediate, duration, minute + duration, zones, fare


def special(rows, requests):
    """Keep one route calculation across consecutive option edits."""
    previous_origin = previous_end = previous_fast = -1
    replies = []
    for a, b, minute, day, fast, reduced, card, spent, tap in rows:
        if a != previous_origin or b != previous_end or fast != previous_fast:
            previous_origin, previous_end, previous_fast = a, b, fast
            if a == b:
                service = stops = duration = zones = 0
            else:
                hops = abs(b - a)
                service = 2 if fast and not (a % 3 or b % 3) else 1
                stops = (hops // 3 if service == 2 else hops) - 1
                duration = hops * 2 + stops
                zones = 1 + abs(a // 5 - b // 5)

        charge = 0
        if service and (not card or tap < 0 or minute >= tap + 90):
            charge = 140 + 60 * zones
            if day < 5 and (420 <= minute < 540 or 960 <= minute < 1080):
                charge += 40
            if reduced:
                charge //= 2
            if card:
                remaining = (420 if reduced else 840) - spent
                if charge > remaining:
                    charge = remaining
        replies.append((service, stops, duration, minute + duration, zones, charge))
    return tuple(replies)


def cases(seed):
    rng = Random(seed)

    def draw(limit):
        return int(rng.random() * limit)

    def station():
        # Hubs attract more boardings than local-only stops.
        return 3 * draw(9) if draw(5) < 2 else draw(25)

    def draft():
        origin, destination = station(), station()
        if origin == destination:
            destination = 24 if origin < 12 else 0
        minute = 360 + draw(961)
        reduced = int(draw(4) == 0)
        spent, tap = 0, -1
        if draw(2):
            spent = min(840, 260 * (1 + draw(4))) // (1 + reduced)
            tap = minute - 15 - draw(166)
        return [origin, destination, minute, draw(7), draw(2), reduced,
                int(draw(4) != 0), spent, tap]

    ordinary = []
    for _ in range(24):
        options = draft()
        ordinary.append(tuple(options))
        for _ in range(7 + draw(4)):
            edit = draw(7)
            if edit < 2:
                change = (5, 15, 30)[draw(3)] * (1 if edit else -1)
                if not max(0, options[8]) <= options[2] + change < 1440:
                    change = -change
                options[2] += change
            elif edit == 2:
                options[4] ^= 1
            elif edit == 3:
                options[6] ^= 1
            elif edit == 4:
                if options[0] == options[1]:
                    options[1] = 24 if options[0] < 12 else 0
                else:
                    options[0], options[1] = options[1], options[0]
            else:
                field = edit - 5
                stop = station()
                if stop == options[field]:
                    stop += 1 if stop < 24 else -1
                options[field] = stop
            ordinary.append(tuple(options))

    adverse = []
    for _ in range(10):
        options = draft()
        reverse = draw(2)
        for stop in range(25):
            options[1] = 24 - stop if reverse else stop
            adverse.append(tuple(options))
    return {'ordinary': (tuple(ordinary), ()), 'adverse': (tuple(adverse), ())}
