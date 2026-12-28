"""Differential checks for integer reports, including rewinds into skipped ranks."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import combinations_with_replacement, permutations
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def ceiling(n, d):
    whole, fraction = divmod(n, d)
    return whole + int(fraction != 0)


def row_value(kind, row, x):
    if kind == "next":
        for record in row:
            if record[0] > x:
                return record
        return None
    if kind == "wrap":
        count, margin, cell = row
        columns = divmod(max(0, x - margin), cell)[0] or 1
        return ceiling(count, columns)
    if kind == "ship":
        units, waste, stock, carton, pallet = row
        order = units * x
        remaining = order + ceiling(order * waste, 1000) - stock
        return ceiling(max(remaining, 0), carton * pallet)
    start, trim, hz, num, den, size = row
    ticks = trim * 1000 * den + (x - start) * hz * num
    if ticks <= 0:
        return 0
    if ticks >= (size - 1) * 1000 * den:
        return size - 1
    return divmod(ticks, 1000 * den)[0]


def reference(payload):
    kind, rows, positions = payload
    return tuple(tuple(row_value(kind, row, x) for row in rows) for x in positions)


def compare(actual, expected, label):
    if type(actual) is not type(expected):
        raise AssertionError((label, type(actual), type(expected)))
    if type(expected) is tuple:
        if len(actual) != len(expected):
            raise AssertionError((label, len(actual), len(expected)))
        for i, (a, b) in enumerate(zip(actual, expected)):
            try:
                compare(a, b, label)
            except AssertionError as exc:
                raise AssertionError((label, "index", i)) from exc
    elif actual != expected:
        raise AssertionError((label, actual, expected))


def timetable_jobs():
    # Deliberately decreasing platform numbers at tied departures.
    routes = tuple(tuple((t, len(times) - j) for j, t in enumerate(times))
                   for length in range(5)
                   for times in combinations_with_replacement((2, 3, 5, 7), length))
    for i, order in enumerate(permutations((1, 2, 4, 5, 8))):
        yield f"order {i}", ("next", routes, order + (7, 3, 6, order[0], order[-1]))


def gap_job(reverse):
    # Half-hour departures, staggered by three seconds between routes.
    routes = tuple(tuple((1800 * j + 3 * i, 1 + (j + 2 * i) % 12)
                         for j in range(1, 17)) for i in range(32))
    middle = tuple(range(13373, 13501))
    positions = ((30000, 0) + middle if reverse else
                 (0, 30000) + middle[::-1])
    return "next", routes, positions + (13500, 30000, 0, 13373)


def certified_next(payload):
    """Demonstrate reuse of one current timetable interval, with exact repeats."""
    _, rows, positions = payload
    exact, answers = {}, []
    current = lower = upper = None
    searches = 0
    for x in positions:
        if x in exact:
            answers.append(exact[x])
            continue
        if (current is None or (lower is not None and x < lower)
                or (upper is not None and x >= upper)):
            lower = upper = None
            values = []
            for route in rows:
                searches += 1
                left, right = 0, len(route)
                while left < right:
                    mid = (left + right) // 2
                    if route[mid][0] > x:
                        right = mid
                    else:
                        left = mid + 1
                if left:
                    previous = route[left - 1][0]
                    if lower is None or lower < previous:
                        lower = previous
                record = route[left] if left < len(route) else None
                if record is not None and (upper is None or record[0] < upper):
                    upper = record[0]
                values.append(record)
            current = tuple(values)
        exact[x] = current
        answers.append(current)
    return tuple(answers), searches


def other_jobs():
    for kind in ("wrap", "next", "ship", "audio"):
        yield "no positions " + kind, (kind, (), ())
        yield "no rows " + kind, (kind, (), (3, 2, 3))
    yield "no events", ("next", ((), ()), (8, 7, 11, 1, 0, 11))
    routes = tuple(((i + 1, 1 + i % 5),) for i in range(32))
    yield "one expiry per step", ("next", routes, tuple(range(33)))
    yield "no requests", ("wrap", ((3, 1, 7),), ())

    cards = tuple((n, p, w) for n in range(1, 19) for p in (0, 2, 7)
                  for w in (1, 2, 5))
    walk = (37, 100, 1) + tuple((31 * i) % 97 + 1 for i in range(97))
    yield "quotient gaps", ("wrap", cards, walk)
    delta = 1 << 96
    shifted = tuple((n, p + delta, w) for n, p, w in cards)
    yield "translated widths", ("wrap", shifted, tuple(x + delta for x in walk))

    materials = tuple((u, waste, stock, box, pallet) for u in (1, 7)
                      for waste in (0, 1, 999) for stock in (0, 13)
                      for box, pallet in ((5, 9), (11, 16), (3, 7)))
    orders = (100, 400, 0, 1, 399) + tuple(i * 29 % 113 for i in range(113))
    yield "stock and waste", ("ship", materials + ((10**40, 0, 7, 1, 2),), orders)
    fast = tuple((u, 13 * u, u * u, 1, 4) for u in range(1, 13))
    yield "large order", ("ship", fast, orders + (delta, 2 * delta, delta + 1))
    yield "equal split", ("ship", fast[:4] + materials[:4], orders)
    yield "slow majority", ("ship", fast[:4] + materials[:5], orders)
    # A large common factor divides the slope and denominator but leaves
    # a remainder in the negative intercept from ceiling the pallet count.
    large = tuple((2500 + i, 0, 9001 + i, 100, 70) for i in range(10))
    yield "reduced intercept", ("ship", large, orders + (1 << 40,))

    # Check the build threshold, negative offsets, saturation and cooldown.
    tracks = tuple((1000 + 7 * i, i, rate, 1, 1, count)
                   for i, (rate, count) in enumerate(((1000, 1), (48000, 300),
                       (999, 41), (9999, 70000), (250, 99), (3000, 4096),
                       (2001, 100), (500, 2), (44100, 1 << 35))))
    probes = (1000, 488, 487, 1511, 1512, 1512, 1001, 999, 0, 5000,
              5003, 1024, 1025, 1026, 5001, 5002, 1, 3, 5, 2, 4, 6)
    for n in (7, 8, 9):
        yield f"track count {n}", ("audio", tracks[:n], probes)
    for den in (536870, 536871, 1 << 34):
        tracks = tuple((23 + i, 1, 1000 * den + 1, 1, den, i + 5) for i in range(9))
        yield f"band denominator {den}", ("audio", tracks, tuple(range(20, 51)) + probes)
    tracks = tuple((delta, trim, 1000 * slope, 1, 1, cap)
                   for trim, slope, cap in ((0, 1 << 22, 1 << 36),
                       ((1 << 31) - 512, 1, 1 << 34), (0, 7, 9), (1, 2, 1),
                       (3, 1, 9), (0, 13, 3000), (1, 1, 2), (4, 2, 101)))
    offsets = (0, -512, 511, -1, 1, 2, 3, 4, 512, 513, -513, 510, 0)
    yield "signed lane ends", ("audio", tracks, tuple(delta + t for t in offsets))
    tracks = tuple((i, i // 2, 17, 7, 23, i + 2) for i in range(12))
    yield "slow tracks", ("audio", tracks + ((12, 99, 44100, 1, 1, 500),),
                          (300, 20000, 0, 10, 299, 301, 504, 1000, 1001, 11, 10))


def main(trial_path, improved_path):
    original = load("trial", trial_path).direct
    improved = load("improved", improved_path).improved
    saved = []
    pages = cells = 0
    jobs = list(timetable_jobs()) + list(other_jobs())
    jobs.extend((("forward gap", gap_job(False)), ("reverse gap", gap_job(True))))
    for label, payload in jobs:
        expected = reference(payload)
        pages += len(expected)
        cells += len(payload[1]) * len(expected)
        baseline = original(payload)
        candidate = improved(payload)
        compare(baseline, expected, label + " direct")
        compare(candidate, expected, label + " improved")
        saved.append((label, expected, baseline, candidate))
        if payload[0] == "next":
            extra, searches = certified_next(payload)
            compare(extra, expected, label + " certificate")
            if label in ("forward gap", "reverse gap", "one expiry per step"):
                print(label, len(candidate), "requests,", len(set(payload[2])),
                      "distinct positions,", len({id(p) for p in candidate}),
                      "retained page objects,", len({id(p) for p in extra}),
                      "with interval reuse,", searches, "certificate row searches")
    for label, expected, baseline, candidate in saved:
        compare(baseline, expected, label + " saved direct")
        compare(candidate, expected, label + " saved improved")
    print("PASS", len(jobs), "jobs,", pages, "pages and", cells,
          "row replies per method, all saved replies rechecked")


if __name__ == "__main__":
    main(*sys.argv[1:])
