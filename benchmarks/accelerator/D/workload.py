"""Cycling club timetables from static route cards and rider pace profiles."""

from itertools import chain
from random import Random


# Each trail has 32 legs. The three rows give distance in metres, ascent
# in metres and rest units offered at the checkpoint after each leg.
_ROUTES = (
    (
        (1001, 1499, 2000, 870, 1650, 1080, 1320, 2100,
         1460, 970, 1610, 1520, 1940, 720, 1850, 1430,
         1620, 1140, 700, 2310, 1880, 930, 1720, 1310,
         1970, 1180, 1240, 2210, 1510, 1340, 1750, 840),
        (10, 20, 0, 4, 12, 5, 16, 9, 2, 0, 7, 15, 8, 0, 6, 14,
         12, 2, 0, 18, 11, 0, 4, 7, 9, 3, 8, 14, 6, 10, 4, 2),
        (0, 1, 0, 0, 0, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0, 3,
         0, 0, 1, 0, 0, 0, 2, 0, 0, 0, 1, 0, 0, 1, 0, 0),
    ),
    (
        (820, 1380, 1730, 2150, 760, 940, 1610, 2380,
         1650, 1450, 1120, 830, 2300, 1640, 1940, 1350,
         970, 1780, 1280, 2430, 760, 1520, 1630, 1820,
         950, 2170, 1750, 1320, 1240, 890, 1420, 1030),
        (18, 43, 38, 71, 2, 8, 13, 49, 59, 28, 4, 7, 19, 42, 63, 14,
         9, 32, 26, 74, 8, 11, 37, 26, 21, 51, 14, 4, 31, 8, 22, 5),
        (0, 0, 0, 2, 0, 1, 0, 0, 2, 0, 0, 0, 1, 0, 3, 0,
         0, 1, 0, 2, 0, 0, 0, 1, 0, 2, 0, 0, 0, 1, 0, 0),
    ),
    (
        (1430, 1270, 950, 1780, 1100, 2610, 940, 770,
         1450, 1360, 2170, 1660, 1540, 1780, 2060, 1270,
         2410, 1150, 780, 1690, 920, 1650, 2370, 1430,
         1860, 1380, 2130, 940, 1280, 1710, 1130, 1440),
        (8, 16, 32, 9, 2, 44, 17, 13, 27, 2, 15, 28, 7, 5, 34, 21,
         43, 4, 17, 8, 14, 27, 41, 12, 34, 15, 22, 9, 11, 35, 5, 3),
        (0, 0, 1, 0, 0, 0, 0, 2, 0, 0, 0, 1, 0, 0, 0, 1,
         0, 0, 0, 0, 3, 0, 0, 0, 1, 0, 0, 0, 2, 0, 0, 0),
    ),
    (
        (630, 910, 1460, 1220, 840, 990, 1700, 1310,
         1530, 1210, 740, 1600, 1940, 1080, 890, 760,
         1130, 1590, 940, 1250, 1410, 720, 1830, 1670,
         1240, 1050, 820, 1100, 1350, 1010, 960, 540),
        (1, 3, 14, 5, 0, 2, 8, 3, 12, 16, 0, 4, 2, 0, 1, 7,
         11, 4, 2, 0, 7, 8, 14, 2, 0, 5, 8, 3, 12, 0, 2, 1),
        (0, 0, 1, 0, 0, 0, 1, 0, 0, 2, 0, 0, 0, 1, 0, 0,
         0, 0, 1, 0, 0, 0, 0, 2, 0, 0, 1, 0, 0, 0, 1, 0),
    ),
)

# Seconds per kilometre, per metre climbed, and per rest unit.
_PACE = ((300, 5, 300), (240, 4, 240), (200, 3, 180), (160, 2, 120))


def label():
    return "Cycling routes and rest stops"


def score(item):
    """Whole seconds for a trip, including only intermediate rest stops."""
    distance, ascent, rests = _ROUTES[item >> 12]
    ride, climb, pause = _PACE[(item >> 10) & 3]
    start, last = (item >> 5) & 31, item & 31
    stop = last + 1
    return ((sum(distance[start:stop]) * ride + 999) // 1000
            + sum(ascent[start:stop]) * climb
            + sum(rests[start:last]) * pause)


def post(value):
    """Round up to a five-minute slot and report minutes."""
    return ((value + 299) // 300) * 5


def _prefixes(group):
    ride, climb, pause = _PACE[group & 3]
    origins, arrivals = [], []
    elapsed = 0
    for metres, gain, units in zip(*_ROUTES[group >> 2]):
        # Milliseconds. Depart after the origin break, arrive before the
        # destination break. Include the rounding bias just once.
        origins.append(299999 - elapsed)
        elapsed += metres * ride + gain * climb * 1000
        arrivals.append(elapsed)
        elapsed += units * pause * 1000
    return origins, arrivals


def special(payload):
    """Share endpoints across overlapping trips, then retain exact quotes."""
    _, frames = payload
    tables = [None] * (len(_ROUTES) * len(_PACE))
    quotes = [None] * (len(tables) << 10)
    answers = []
    for _, items in frames:
        row = []
        for item in items:
            value = quotes[item]
            if value is None:
                group = item >> 10
                table = tables[group]
                if table is None:
                    tables[group] = table = _prefixes(group)
                origins, arrivals = table
                value = (origins[(item >> 5) & 31] + arrivals[item & 31]) // 300000 * 5
                quotes[item] = value
            row.append(value)
        answers.append(tuple(row))
    return tuple(answers)


def _boards(rng):
    # Two clubs on each of the most popular trails share some favourites.
    sections = [(a << 5) | b for a in range(32) for b in range(a, 32)
                if 4 <= b - a + 1 <= 20]
    pools = []
    for _ in _ROUTES:
        rng.shuffle(sections)
        pools.append((sections[:12], sections[12:]))
    routes = list(range(len(_ROUTES)))
    rng.shuffle(routes)
    routes.extend(routes[:2])
    profiles = ((0, 1), (1, 2), (2, 3), (0, 2), (1, 2), (2, 3))
    refresh = (1, 2, 3, 5, 8, 12)
    boards = [()] * len(routes)
    frames = []
    for _ in range(30):
        for i, route in enumerate(routes):
            if not boards[i] or rng.randrange(refresh[i]) == 0:
                favourites, others = pools[route]
                picks = rng.sample(favourites, 7) + rng.sample(others, rng.randint(5, 9))
                boards[i] = tuple((route << 12) | (pace << 10) | section
                                  for section in picks for pace in profiles[i])
        frames.append(((), tuple(chain.from_iterable(boards))))
    return (), tuple(frames)


def _catalogue(rng):
    # Pages of distinct trip proposals from a regional timetable export.
    proposals = [(group << 10) | (a << 5) | b
                 for group in range(len(_ROUTES) * len(_PACE))
                 for a in range(32) for b in range(a, 32)]
    rng.shuffle(proposals)
    frames = []
    offset = 0
    for _ in range(28):
        end = offset + rng.randint(144, 208)
        frames.append(((), tuple(proposals[offset:end])))
        offset = end
    return (), tuple(frames)


def cases(seed):
    rng = Random(seed)
    return {"ordinary": _boards(rng), "adverse": _catalogue(rng)}
