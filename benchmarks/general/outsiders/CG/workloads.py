"""Compile ordered departure patterns into transit timetable columns."""

from random import Random


def label():
    return ("Publish two weeks of departures and stop times for four bus corridors",
            "Reissue a weekend timetable for just one corridor")


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # Four corridors with eight routes each. Each route has eight variants.
    corridors = bytearray()
    routes = bytearray()
    stops = [bytearray() for _ in range(8)]
    service = []
    for corridor in range(4):
        segments = tuple(3 + pick(4) for _ in stops)
        for branch in range(8):
            route = 8 * corridor + branch
            turn = 5 + pick(2)
            service.append((pick(12), 1 + pick(2), 2 + pick(2), 3 + pick(2)))
            for variant in range(8):
                corridors.append(corridor)
                routes.append(route + 1)
                peak = variant & 1
                limited = variant & 2
                last = turn if variant & 4 else len(stops) - 1
                minute = 0
                for j, segment in enumerate(segments):
                    minute += segment + peak
                    if j <= last and (not limited or j in (0, 2, 4, last)):
                        stops[j].append(minute)
                        minute += 1  # dwell after a scheduled stop
                    else:
                        stops[j].append(255)

    spec = ("print", 4, bytes(corridors), bytes(routes), tuple(map(bytes, stops)))

    def departures(days, route_ids):
        trips = bytearray()
        for day in days:
            weekend = day % 7 >= 5
            for slot in range(64):
                peak = not weekend and (4 <= slot < 12 or 40 <= slot < 48)
                for route in route_ids:
                    phase, rush, normal, reduced = service[route]
                    period = reduced if weekend else rush if peak else normal
                    if (slot - phase) % period:
                        continue
                    limited = pick(8) < (4 if peak else 1)
                    short = pick(6) == 0
                    trips.append(8 * route + peak + 2 * limited + 4 * short)
        return bytes(trips)

    regular = departures(range(14), range(32))
    first_route = 8 * pick(4)
    weekend = departures((5, 6), range(first_route, first_route + 8))
    return {"ordinary": (regular, spec), "adverse": (weekend, spec)}


def special(payload):
    """Keep the trip variants until every stop column has been produced."""
    data, spec = payload
    kind, count, corridor, route, stops = spec
    if kind != "print":
        raise ValueError(kind)
    codes = [bytearray() for _ in range(count)]
    for code, group in enumerate(corridor):
        codes[group].append(code)

    alphabet = bytes(range(256))
    out = []
    for group_codes in codes:
        drop = alphabet.translate(None, group_codes)
        trips = data.translate(None, drop)
        out.append(trips.translate(route))
        for table in stops:
            out.append(trips.translate(table).replace(b"\xff", b""))
    return tuple(out)
