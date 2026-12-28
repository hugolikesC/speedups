"""Find the first published fare offer for a stop, ticket mode and priority."""

from random import Random


def project(row):
    stop, mode, priority, line, minutes, cents = row
    return 4 * stop + 2 * mode + priority


def special(rows, requests):
    if not requests:
        return ()
    first = {}
    remember = first.setdefault
    for index, (stop, mode, priority, line, minutes, cents) in enumerate(rows):
        remember(4 * stop + 2 * mode + priority, index)
    get = first.get
    return tuple(get(wanted, -1) for wanted in requests)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # Local and express routes serve ten advertised stops per corridor.
    # The last corridor is outside the transfer agreement.
    corridors = 8 + pick(5)
    sales, transfers = [], []
    for corridor in range(1, corridors + 1):
        base = 200 + 10 * pick(6)
        premium = 45 + 5 * pick(7)
        for position in range(1, 11):
            stop = 100 * corridor + position
            fare = base + 30 * ((position - 1) // 4)
            local = 4 + 3 * position + pick(5)
            express = 8 + 2 * position + pick(4)
            for line, minutes, cents, credit in (
                (100 + corridor, local, fare, 50),
                (200 + corridor, express, fare + premium, 110),
            ):
                sales.append((stop, line, minutes, cents))
                if corridor != corridors:
                    transfers.append((stop, line, minutes, cents - credit))

    # Keep all offers in both published views. Each list covers many stops.
    feed = []
    for mode, offers in enumerate((sales, transfers)):
        for stop, line, minutes, cents in sorted(offers, key=lambda x: (x[3], x[2], x[1], x[0])):
            feed.append((stop, mode, 0, line, minutes, cents))
        for stop, line, minutes, cents in sorted(offers, key=lambda x: (x[2], x[3], x[1], x[0])):
            feed.append((stop, mode, 1, line, minutes, cents))
    rows = tuple(feed)

    # Start with a request to compare the cheapest and quickest trips.
    first_stop = 100 * (1 + pick(corridors)) + 1 + pick(10)
    ordinary = [4 * first_stop, 4 * first_stop + 1]
    for _ in range(32 + pick(5)):
        corridor = 1 + pick(corridors)
        stop = 100 * corridor + 1 + pick(10)
        mode = pick(2)
        priority = pick(2)
        ordinary.append(4 * stop + 2 * mode + priority)
        if mode and corridor == corridors:
            ordinary.append(4 * stop + priority)
        elif pick(3) == 0:
            ordinary.append(4 * stop + 2 * mode + (1 - priority))
    outside = 100 * corridors + 1 + pick(10)
    ordinary.extend((4 * outside + 2, 4 * outside))

    # A short queue after an event wants two adjacent stops on the
    # outside corridor. The desk tries a transfer before a new fare.
    adverse = []
    venue = 100 * corridors + 1 + pick(9)
    queue = [(venue, 0), (venue + 1, 1)]
    queue.extend((venue + pick(2), pick(2)) for _ in range(4 + pick(4)))
    for stop, priority in queue:
        adverse.extend((4 * stop + 2 + priority, 4 * stop + priority))

    return {"ordinary": (rows, tuple(ordinary)), "adverse": (rows, tuple(adverse))}
