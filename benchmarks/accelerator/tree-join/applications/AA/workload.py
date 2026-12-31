"""Synthetic parcel evidence along shared conveyors and across shifts."""

from random import Random


def _score(rng):
    # Ordinary confirmations are most common. Zero means inconclusive.
    return rng.choice((1, 1, 1, 1, 1, 1, 2, 2, 0, -1, -1, -2))


def _loads(rng, n):
    belts = range(1, rng.randint(4, 8) + 1)
    parcels = []
    run_belts = []
    shift = tote = 0
    while len(parcels) < n:
        shift += 1
        for belt in rng.sample(belts, rng.randint(3, len(belts))):
            run_belts.append(belt)
            run = len(run_belts)
            for _ in range(rng.randint(4, 9)):
                tote += 1
                size = min(n - len(parcels), rng.randint(4, 10))
                parcels.extend((_score(rng), shift, run, tote) for _ in range(size))
                if len(parcels) == n:
                    return tuple(parcels), tuple(run_belts), tote, shift


def _fanouts(rng, keys, cap, n):
    # Reserve one row for every key before allocating any optional rows.
    spare = n - len(keys)
    for key in keys:
        extra = rng.randrange(min(cap, spare + 1))
        spare -= extra
        yield key, 1 + extra


def generate(seed, n):
    """Build a parcel log and the related inspection records."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 through 8192")
    rng = Random(seed)
    parcels, belts, totes, shifts = _loads(rng, n)

    # Each run uses one physical belt, possibly tested more than once.
    tests = tuple(
        (_score(rng), run, belts[run - 1], trial)
        for run, count in _fanouts(rng, range(1, len(belts) + 1), 2, n)
        for trial in range(1, count + 1)
    )
    # A belt keeps its route between shifts. Belts may share stations.
    stations = range(1, rng.randint(6, 14) + 1)
    used_belts = tuple(dict.fromkeys(belts))
    stops = tuple(
        (_score(rng), belt, step, station)
        for belt, count in _fanouts(rng, used_belts, 4, n)
        for step, station in enumerate(rng.sample(stations, count), 1)
    )
    used_stations = tuple(dict.fromkeys(row[3] for row in stops))
    sensors = tuple(
        (_score(rng), channel, station, rng.randint(1, 4))
        for station, count in _fanouts(rng, used_stations, 3, n)
        for channel in range(1, count + 1)
    )
    scans = tuple(
        (_score(rng), rng.randint(1, 12), tote, attempt)
        for tote, count in _fanouts(rng, range(1, totes + 1), 3, n)
        for attempt in range(1, count + 1)
    )
    audits = tuple(
        (_score(rng), check, rng.randint(1, 5), shift)
        for shift, count in _fanouts(rng, range(1, shifts + 1), 4, n)
        for check in range(1, count + 1)
    )
    tables = parcels, tests, stops, sensors, scans, audits
    edges = ((0, 2, 1), (1, 2, 1), (2, 3, 2), (0, 3, 2), (0, 1, 3))
    return tables, edges, 1
