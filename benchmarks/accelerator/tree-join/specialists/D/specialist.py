"""Exact home scores for the five-table temperature audit."""

from itertools import chain


def _branch(rows, history, history_key, output_key):
    # Each reference selects a meter, and each profile selects a lot.
    factors = {}
    factor = factors.get
    for row in history:
        key = row[history_key]
        count, total = factor(key, (0, 0))
        factors[key] = count + 1, total + row[0]

    result = {}
    previous = result.get
    last = match = None
    for row in rows:
        if row[1] != last:
            last = row[1]
            match = factor(last)
        if match is not None:
            key = row[output_key]
            count, total = previous(key, (0, 0))
            result[key] = count + match[0], total + row[0] * match[1]
    return result


def solve(tables, edges, group):
    if group != 1 or edges != ((0, 2, 2), (0, 3, 3), (2, 1, 2), (1, 1, 1)):
        raise ValueError("expected the home temperature audit schema")
    readings, references, profiles, bench, certificates = tables
    if not all(tables):
        return ()
    trials = _branch(references, certificates, 1, 2)
    if not trials:
        return ()
    probes = _branch(profiles, bench, 2, 3)
    if not probes:
        return ()

    by_trial, by_probe = trials.get, probes.get
    homes = {}
    previous = homes.get
    stream = iter(readings)
    weight, home, trial, probe = next(stream)
    copies = 1
    # A noninteger sentinel closes the last run without copying the input.
    for w, h, t, p in chain(stream, ((0, None, None, None),)):
        if t == trial and p == probe and h == home:
            copies += 1
            weight += w
            continue
        a = by_trial(trial)
        b = by_probe(probe)
        if a is not None and b is not None:
            count, total = previous(home, (0, 0))
            homes[home] = (count + copies * a[0] * b[0],
                           total + weight * a[1] * b[1])
        weight, home, trial, probe = w, h, t, p
        copies = 1
    return tuple((home,) + homes[home] for home in sorted(homes))
