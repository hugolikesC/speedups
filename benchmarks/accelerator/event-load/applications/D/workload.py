"""Main-lot pressure from multiplex screenings and evening overflow bays."""

from collections import Counter
from itertools import accumulate
from random import Random


def generate(seed, n, horizon):
    if not n:
        return horizon, ()
    bits = Random(seed).getrandbits

    def draw(bound):
        return (bits(32) * bound) >> 32

    # Approximately 540 parking records per venue day, including the
    # temporary arrangements. All source times use whole minutes.
    days = (n + 539) // 540
    minutes = 1440 * days
    weekday = draw(7)
    shows = []
    records = []
    for day in range(days):
        midnight = 1440 * day
        weekend = (weekday + day) % 7 >= 5
        for screen in range(3):
            duration = 96 + draw(47) + 15  # feature and trailers
            stagger = midnight + 10 * screen + 5 * draw(4)
            for slot, opening in enumerate((620, 815, 1010, 1205)):
                start = stagger + opening
                show = (start, start + duration)
                appeal = (2, 3, 5, 6)[slot] + draw(3)
                if weekend:
                    appeal += 4 if slot < 2 else 2
                shows.extend([show] * appeal)

        if n >= 2:
            # A neighbouring business lends its bays after closing.
            records.append((midnight + 990 + 15 * draw(5),
                            midnight + 1435, -(12 + draw(31))))
        if n >= 18:
            # Staff hold a block of marked bays during the closing shift.
            records.append((midnight + 945 + 15 * draw(4),
                            midnight + 1435, 4 + draw(8)))

    while len(records) < n:
        start, finish = shows[draw(len(shows))]
        group = draw(100)
        bays = 1 if group < 88 else (2 if group < 98 else 5)
        early = 4 + draw(15) + draw(19)
        if draw(12) == 0:
            early += 40  # guests who dine before the film
        departure = finish + 5 + draw(9) + draw(12)
        records.append((start - early, departure, bays))

    # Book any tick touched by a vehicle, but credit borrowed bays only
    # for whole ticks. An opening shorter than one tick can vanish.
    events = []
    for a, b, load in records:
        if load < 0:
            begin = (a * horizon + minutes - 1) // minutes
            end = max(begin, b * horizon // minutes)
        else:
            begin = a * horizon // minutes
            end = (b * horizon + minutes - 1) // minutes
        events.append((begin, end, load))
    return horizon, tuple(events)


def direct(horizon, events):
    change = [0] * (horizon + 1)
    for arrival, departure, bays in events:
        change[arrival] += bays
        change[departure] -= bays
    change.pop()
    return tuple(sorted(Counter(accumulate(change)).items()))
