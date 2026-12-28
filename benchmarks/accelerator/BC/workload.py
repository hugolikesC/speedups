"""Convert daily campground work estimates into staffing blocks."""

from random import Random
from struct import Struct, error


_BLOCK_MINUTES = 210


def label():
    return "Daily campground staffing"


def _arrivals(count):
    # Registrations and preparation of check-in packets in batches of twelve.
    return 5 * count + 10 * ((count + 11) // 12)


def _departures(count):
    # Inspect vacated pitches and reload a supply cart every six pitches.
    return 8 * count + 6 * ((count + 5) // 6)


def _washhouses(occupied, houses):
    if not houses:
        return 0
    capacity = 16 * houses
    rounds = 1 + (occupied + capacity - 1) // capacity
    return rounds * (4 + 12 * houses)


def score(item):
    arrivals = item & 255
    departures = (item >> 8) & 255
    occupied = (item >> 16) & 255
    houses = (item >> 24) & 15
    loops = (item >> 28) & 15
    return (_arrivals(arrivals) + _departures(departures) + occupied
            + 8 * loops + _washhouses(occupied, houses))


def post(value):
    return (value + _BLOCK_MINUTES - 1) // _BLOCK_MINUTES


def special(payload):
    _, frames = payload
    # Factor the daily total before lookup. Include the rounding offset once.
    desk = [_arrivals(i) + _BLOCK_MINUTES - 1 for i in range(256)]
    vacated = [_departures(i) for i in range(256)]
    rounds = [[_washhouses(16 * g, h) for g in range(17)] for h in range(16)]
    layouts = [(8 * (code >> 4), rounds[code & 15]) for code in range(256)]
    unpack = Struct("<4B").iter_unpack
    results = []
    for _, items in frames:
        pack = Struct(f"<{len(items)}I").pack
        try:
            data = pack(*items)
        except error:
            # Only the low word carries counts, including for signed containers.
            data = pack(*(x & 0xFFFFFFFF for x in items))
        answers = []
        for incoming, leaving, occupied, layout in unpack(data):
            patrol, service = layouts[layout]
            adjusted = (desk[incoming] + vacated[leaving] + occupied
                        + patrol + service[(occupied + 15) >> 4])
            answers.append(adjusted // _BLOCK_MINUTES)
        results.append(tuple(answers))
    return tuple(results)


def _record(arrivals, departures, occupied, houses, loops):
    return arrivals | (departures << 8) | (occupied << 16) | (houses << 24) | (loops << 28)


def _part(count, percent):
    return (count * percent + 50) // 100


def _ordinary(pick):
    # A five-week planning run for a fixed group of campgrounds.
    parks = []
    occupancy = []
    for _ in range(144):
        capacity = 36 + pick(185)
        loops = 1 + (capacity - 1) // (18 + pick(17))
        houses = 0 if pick(8) == 0 else 1 + (capacity - 1) // (35 + pick(31))
        parks.append((capacity, houses, loops))
        occupancy.append(_part(capacity, 40 + pick(46)))

    frames = []
    for day in range(35):
        weekday = day % 7
        items = []
        for i, (capacity, houses, loops) in enumerate(parks):
            if weekday in (4, 5):
                turnover, fill = 15 + pick(21), 65 + pick(31)
            elif weekday == 6:
                turnover, fill = 55 + pick(36), 5 + pick(26)
            else:
                turnover, fill = 12 + pick(31), 18 + pick(30)
            outgoing = _part(occupancy[i], turnover)
            staying = occupancy[i] - outgoing
            incoming = _part(capacity - staying, fill)
            occupancy[i] = staying + incoming
            items.append(_record(incoming, outgoing, occupancy[i], houses, loops))
        frames.append(((), tuple(items)))
    return (), tuple(frames)


def _adverse(pick):
    # Fresh layout proposals for busy temporary event campgrounds.
    frames = []
    for _ in range(32):
        items = []
        for _ in range(138 + pick(61)):
            capacity = 96 + pick(160)
            loops = 3 + pick(min(15, capacity // 10) - 2)
            houses = pick(1 + min(15, capacity // 12))
            previous = _part(capacity, 55 + pick(46))
            outgoing = _part(previous, 40 + pick(61))
            staying = previous - outgoing
            incoming = _part(capacity - staying, 55 + pick(46))
            items.append(_record(incoming, outgoing, staying + incoming, houses, loops))
        frames.append(((), tuple(items)))
    return (), tuple(frames)


def cases(seed):
    draw = Random(seed).random

    def pick(limit):
        return int(draw() * limit)

    return {"ordinary": _ordinary(pick), "adverse": _adverse(pick)}
