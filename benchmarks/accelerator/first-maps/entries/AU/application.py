"""Extract a bay column from compact transit departure records."""

from operator import itemgetter


def label():
    return "Boarding bay letters for transit departure signs"


def unique(seed, n):
    # Sixteen terminals, eight routes at each and a departure every 15 minutes.
    network, phase = divmod(seed - 1, 15)
    first_stop, first_route = divmod(network, 1000)
    rows = []
    for i in range(n):
        interval, service = divmod(i, 128)
        terminal, lane = divmod(service, 8)
        minute = 300 + 15 * interval + (phase + 2 * lane + terminal) % 15
        stop = first_stop + terminal + 1
        route = (first_route + service) % 1000 + 1
        bay = chr(65 + (lane + phase) % 8)
        rows.append(f"{minute // 60:02d}:{minute % 60:02d} S{stop:05d} {route} {bay}")
    return tuple(rows)


def convert(item):
    return item[-1]


def fast(items):
    return tuple(map(itemgetter(-1), items))
