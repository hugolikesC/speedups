"""Resolve station reports to the latest profile in a regional registry."""

from random import Random


def project(row):
    return 1000 * row[1] + row[2]


def special(rows, requests):
    """Index local station numbers for the districts in this batch."""
    districts = {code // 1000: {} for code in requests}
    lookup = districts.get
    for index, row in enumerate(rows):
        local = lookup(row[1])
        if local is not None:
            local.setdefault(row[2], index)
    return tuple(districts[code // 1000].get(code % 1000, -1)
                 for code in requests)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def sample(population, size):
        pool = list(population)
        for i in range(size):
            j = i + pick(len(pool) - i)
            pool[i], pool[j] = pool[j], pool[i]
        return pool[:size]

    districts = range(10, 22)
    size = 64 + pick(9)
    numbers = range(1, size + 1)
    history = []
    for district in districts:
        revised = set(sample(numbers, 12 + pick(13)))
        for number in numbers:
            day = 600 + pick(2800)
            elevation = pick(2100) - 30
            tip = (100, 200, 250, 500)[pick(4)]
            offset = pick(61) - 30
            history.append((day, district, number, elevation, tip, offset))
            if number in revised:
                older = day - 30 - pick(500)
                history.append((older, district, number, elevation, tip,
                                offset + (1 + pick(8)) * (1 - 2 * pick(2))))
    history.sort(key=lambda row: row[0], reverse=True)
    rows = tuple(history)

    # A gateway uploads eight polling rounds from its local stations.
    district = districts[pick(len(districts))]
    nearby = sample(numbers, 7) + [size + 1 + pick(12)]
    ordinary = tuple(1000 * district + number for _ in range(8)
                     for number in sample(nearby, len(nearby)))

    # A regional restart brings one report from each of many stations.
    arrivals = []
    for serial in sample(range(len(districts) * size), 56):
        area, local = divmod(serial, size)
        arrivals.append(1000 * districts[area] + local + 1)
    for district in sample(districts, 8):
        arrivals.append(1000 * district + size + 1 + pick(12))
    adverse = tuple(sample(arrivals, len(arrivals)))
    return {"ordinary": (rows, ordinary), "adverse": (rows, adverse)}
