"""Exact inspection bundles for the fixed parcel, conveyor and audit schema."""

from itertools import chain


def _run_totals(tests, stops, sensors):
    # First combine alternative sensor records at a station.
    stations = {}
    for weight, _, station, _ in sensors:
        count, total = stations.get(station, (0, 0))
        stations[station] = count + 1, total + weight

    belts = {}
    for weight, belt, _, station in stops:
        sensor = stations.get(station)
        if sensor is not None:
            count, total = belts.get(belt, (0, 0))
            belts[belt] = count + sensor[0], total + weight * sensor[1]
    if not belts:
        return {}

    runs = {}
    for weight, run, belt, _ in tests:
        route = belts.get(belt)
        if route is not None:
            count, total = runs.get(run, (0, 0))
            runs[run] = count + route[0], total + weight * route[1]
    return runs


def solve(tables, edges, group):
    """Return sorted (shift, bundle count, weighted total) triples."""
    if group != 1 or edges != ((0, 2, 1), (1, 2, 1), (2, 3, 2), (0, 3, 2), (0, 1, 3)):
        raise ValueError("expected the parcel inspection schema")
    parcels, tests, stops, sensors, scans, audits = tables
    if not all(tables):
        return ()
    runs = _run_totals(tests, stops, sensors)
    if not runs:
        return ()

    totes = {}
    for weight, _, tote, _ in scans:
        count, total = totes.get(tote, (0, 0))
        totes[tote] = count + 1, total + weight

    # One scan lookup per adjacent triple, one test lookup per shift/run.
    shifts = {}
    rows = iter(parcels)
    parcel_sum, shift, run, tote = next(rows)
    parcel_count = 1
    run_count = run_sum = 0
    # None differs from every permitted key and flushes both accumulators.
    for weight, s, r, t in chain(rows, ((0, None, None, None),)):
        if t == tote and r == run and s == shift:
            parcel_count += 1
            parcel_sum += weight
            continue

        scan = totes.get(tote)
        if scan is not None:
            run_count += parcel_count * scan[0]
            run_sum += parcel_sum * scan[1]

        if r != run or s != shift:
            test = runs.get(run)
            if test is not None and run_count:
                count, total = shifts.get(shift, (0, 0))
                shifts[shift] = count + run_count * test[0], total + run_sum * test[1]
            run_count = run_sum = 0

        shift, run, tote = s, r, t
        parcel_count, parcel_sum = 1, weight

    if not shifts:
        return ()
    # Each audit applies to the entire shift, including disjoint parcel runs.
    answers = {}
    for weight, _, _, shift in audits:
        partial = shifts.get(shift)
        if partial is not None:
            count, total = answers.get(shift, (0, 0))
            answers[shift] = count + partial[0], total + partial[1] * weight
    return tuple((shift, *answers[shift]) for shift in sorted(answers))
