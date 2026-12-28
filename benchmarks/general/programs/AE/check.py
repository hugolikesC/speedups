"""Protocol, differential and constraint-visit checks."""

from random import Random

import trial


def verify_type(x, depth=0):
    if type(x) is tuple:
        assert depth < 12
        for value in x:
            verify_type(value, depth + 1)
    elif type(x) is int:
        assert x.bit_length() <= 256
    elif type(x) is str:
        assert x.isascii()
    else:
        assert x is None or type(x) in (bytes, bool)


def oracle(payload):
    kind, rows = payload
    results = []
    for _, q, active in rows:
        if kind == "stock":
            fits = all(total - held >= units * q for total, held, units in active)
        elif kind == "meeting":
            fits = all(max(a, q[0]) >= min(b, q[1]) for a, b in active)
        else:
            fits = all((x-q[0])**2 + (y-q[1])**2 >= (r+q[2])**2
                       for x, y, r in active)
        results.append(fits)
    return tuple(results)


def compare(payload, saved):
    expected = oracle(payload)
    for algorithm in (trial.optimized, trial.direct, trial.strong, trial.optimized):
        actual = algorithm(payload)
        assert type(actual) is tuple and all(type(a) is bool for a in actual)
        assert actual == expected
        saved.append((actual, expected))


def counts(payload):
    """Count full-scan visits and all speculative tests, including repeats."""
    kind, rows = payload
    reject, find = trial._rules(kind)

    def probe(q, item):
        nonlocal probes, stops
        probes += 1
        result = reject(q, item)
        stops += result
        return result

    def search(q, active):
        nonlocal scans, visits
        scans += 1
        i = find(q, active)
        visits += len(active) if i < 0 else i + 1
        return i

    scans = visits = probes = stops = 0
    expected = tuple(search(q, a) < 0 for _, q, a in rows)
    totals = [visits]
    for policy in (trial._last, trial._several):
        scans = visits = probes = stops = 0
        assert policy(kind, rows, probe, search) == expected
        # On a switch to direct order the unconsumed suffix bypasses search.
        for _, query, active in rows[scans + stops:]:
            search(query, active)
        totals.extend((scans, visits, probes, visits + probes))
    return totals


def extras(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    for kind in ("stock", "meeting", "fixture"):
        yield kind, ()
        rows = []
        for t in range(240):
            group = (pick(5) - 2) * 8  # force aliases in a single bucket
            if kind == "stock":
                query = 1 + pick(5)
                good, bad = (15, 0, 3), (2, 2, 1)
            elif kind == "meeting":
                query = (5, 15)
                good, bad = (0, 5), (14, 17)
            else:
                query = (-2, 3, 2)
                good, bad = (1, 7, 3), (1, 6, 3)
            n = pick(38)
            items = [good] * n
            if n and t % 4:
                position = (t // 4) % n
                items[position if t % 2 else n-1-position] = bad
                if t % 5 == 0:
                    items[pick(n)] = bad
            rows.append((group, query, tuple(items)))
        yield kind, tuple(rows)
        yield kind, tuple(reversed(rows))


def main():
    labels = trial.label()
    assert type(labels) is tuple and len(set(labels)) == len(labels) == 4
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in labels)
    saved = []
    print("seed case direct [scans visits probes total] for strong then optimized")
    previous = {}
    for seed in (1, 2):
        cases = trial.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("first", "second", "third", "adverse")
        assert cases == trial.cases(seed)
        for key, payload in cases.items():
            assert payload != previous.get(key)
            verify_type(payload)
            assert len(repr(payload)) < 1 << 20
            compare(payload, saved)
            print(seed, key, *counts(payload))
        for payload in extras(seed):
            compare(payload, saved)
        previous = cases
    assert all(actual == expected for actual, expected in saved)
    print("All checks passed.")


if __name__ == "__main__":
    main()
