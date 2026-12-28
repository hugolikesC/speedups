"""Differential checks for complete editable views and a rounded-rate guard."""

import importlib.util
from itertools import permutations, product
import sys


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def nearest(value, divisor):
    whole, remainder = divmod(value, divisor)
    return whole + int(2 * remainder >= divisor)


def reference(job):
    tag, n, initial, batches = job
    cells = list(initial)
    frames = []
    for batch in ((), *batches):
        for i, value in batch:
            cells[i] = value
        if tag == "shuttle":
            rows = []
            for start in range(n):
                path = []
                for _ in range(3):
                    start = cells[start]
                    path.append(start)
                rows.append(tuple(path))
        else:
            rows = []
            for a, b, c in zip(cells[:n], cells[n:2*n], cells[2*n:3*n]):
                if tag == "order":
                    subtotal = a * b
                    rows.append(nearest(10000 * subtotal - subtotal * cells[3*n+c], 10000))
                else:
                    rows.append(nearest(a * b + (255 - a) * c, 255))
        frames.append(tuple(rows))
    return tuple(frames)


def guarded_order(job):
    """Rebuild on any row edit or failed guard, otherwise share the frame."""
    _, n, initial, batches = job
    cells = list(initial)
    builds = probes = 0

    def build():
        rows, bounds = [], {}
        for i in range(n):
            g = cells[i] * cells[n+i]
            key = 3*n + cells[2*n+i]
            amount = (g * (10000 - cells[key]) + 5000) // 10000
            rows.append(amount)
            if not g:
                continue
            # For this rounded answer, lo <= g * discount <= hi.
            center = 10000 * (g - amount)
            lo, hi = center - 4999, center + 5000
            if g < 0:
                lo, hi = hi, lo
            lo, hi = -((-lo) // g), hi // g
            if key in bounds:
                left, right = bounds[key]
                lo, hi = max(left, lo), min(right, hi)
            bounds[key] = lo, hi
        return tuple(rows), bounds

    frame, bounds = build()
    builds += 1
    frames = [frame]
    for batch in batches:
        valid = True
        for key, value in dict(batch).items():
            if cells[key] == value:
                continue
            cells[key] = value
            if key < 3*n:
                valid = False
            elif valid and key in bounds:
                probes += 1
                lo, hi = bounds[key]
                valid = lo <= value <= hi
        if not valid:
            frame, bounds = build()
            builds += 1
        frames.append(frame)
    return tuple(frames), builds, probes


def require_exact(actual, expected, method, job):
    def equal(a, b):
        if type(a) is not type(b):
            return False
        if type(b) is tuple:
            return len(a) == len(b) and all(equal(x, y) for x, y in zip(a, b))
        return a == b

    if equal(actual, expected):
        return
    if type(actual) is tuple:
        for pos, (got, want) in enumerate(zip(actual, expected)):
            if not equal(got, want):
                prefix = (*job[:3], job[3][:pos])
                raise AssertionError((method, "first differing frame", pos, prefix, got, want))
    raise AssertionError((method, "outer type or length", job, actual))


def equivalent(job):
    """Keep last writes, reverse their order and prepend redundant writes."""
    tag, n, cells, batches = job
    state = list(cells)
    revised = []
    for batch in batches:
        final = dict(batch)
        writes = [(key, state[key]) for key in final]
        writes.extend(reversed(tuple(final.items())))
        revised.append(tuple(writes))
        for key, value in batch:
            state[key] = value
    return tag, n, cells, tuple(revised)


def orders():
    # Reach the packed path before each of the 10001 legal discounts.
    for start in range(0, 10001, 100):
        gross = (1, 9999, 200, 2**32 - 1)
        initial = (1,) * 4 + gross + (0,) * 4 + ((start + 2) % 10001,)
        warm = ((12, (start + 1) % 10001),)
        edits = tuple(((12, d),) for d in range(start, min(start + 100, 10001)))
        yield "order", 4, initial, (warm,) + edits

    # Cross every fractional byte boundary, then the scalar fallback.
    for bits in (2, 10, 18, 26, 32, 64):
        for delta in (-1, 0, 1):
            g = (1 << bits) + delta
            initial = (1,) * 4 + (g, g, g-1, 1) + (0,) * 4 + (0,)
            rates = (1, 9999, 5001, 5000, 4999, 0, 10000)
            yield "order", 4, initial, tuple(((12, d),) for d in rates)

    # A hidden rate change must be stored when the next edit exposes it.
    yield "order", 2, (1, 0, 200, 10000, 0, 0, 1250), (
        ((6, 1275),), ((1, 1),), ((6, 1250), (1, 0), (6, 1275)), ())
    yield "order", 1, (0, 5, 0, 10000), ()
    yield "order", 1, (1, 1, 0, 5000), ((), ((3, 5001),), ((3, 4999),))

    # Transition between packed frames, sparse edits and changed membership.
    n = 12
    initial = (1,) * n + tuple(range(91, 103)) + (0, 1, 2) * 4 + (100, 200, 300)
    broad = tuple(tuple((36+j, d+j) for j in range(3)) for d in (300, 400, 500))
    mixed = (((36, 401),), ((38, 0), (24, 1), (0, 0), (0, 5), (12, 999)),
             ((1, 0), (37, 10000), (25, 2)), (), ((1, 2), (25, 1), (1, 1)))
    job = "order", n, initial, broad + mixed + broad
    yield job
    yield equivalent(job)

    # Exercise the documented scalar fallback on signed adjustments and
    # unusual rates, including a return to ordinary packed prices.
    initial = (1,) * 4 + (200, 250, 390, 670) + (0,) * 4 + (0,)
    yield "order", 4, initial, (
        ((12, 1225),), ((12, 1226),), ((12, -1),), ((12, 10001),),
        ((12, 1275),), ((4, -200),), ((12, 1250),), ((12, 1225),),
        ((4, 200), (12, 1250)), ((12, 0),), ((12, 1275),))


def layers():
    for a, b in product((0, 1, 127, 128, 254, 255), repeat=2):
        job = "layers", 2, (a, b, 0, 255, 255, 0), (
            ((0, 0), (1, 255)), ((2, 230), (5, 45)),
            ((0, 255), (1, 0)), ((2, 0), (2, 230)), (),
            ((3, 17), (1, 128), (1, 127), (3, 44)), ((4, 22), (0, 1)))
        yield job
        yield equivalent(job)
    yield "layers", 1, (0, 0, 255), tuple(((0, i),) for i in range(256))


def graphs():
    # All ordered three-vertex graph pairs, restoring the start in between.
    tables = tuple(product(range(3), repeat=3))
    for links in tables:
        edits = []
        for other in tables:
            changed = [i for i in range(3) if links[i] != other[i]]
            edits.append(tuple((i, other[i]) for i in changed))
            edits.append(tuple((i, links[i]) for i in changed))
        yield "shuttle", 3, links, tuple(edits)

    # Same swaps, first on a permutation and then forced off the swap path.
    for links in permutations(range(4)):
        edits = []
        for i in range(4):
            for j in range(i):
                edits.extend((((i, links[j]), (j, links[i])),
                              ((j, links[j]), (i, links[i]))))
        # Leave the swap path with a nontrivial permutation in memory,
        # merge into a hub, then restore all the readers.
        edits.extend((edits[0], tuple((i, 0) for i in range(4)),
                      tuple(enumerate(links)), edits[0]))
        job = "shuttle", 4, links, tuple(edits)
        yield job
        yield equivalent(job)
    yield "shuttle", 1, (0,), ((), ((0, 0), (0, 0)))
    yield "shuttle", 9, (0,) * 9, (
        ((0, 8), (1, 8), (8, 1)), ((0, 0), (8, 0), (1, 0)),
        tuple((i, i) for i in range(9)), tuple((i, 2) for i in range(9)))


def quotes(crossing):
    bands, n = 24, 192
    prices = tuple(200 - 8 * (i // bands) for i in range(n))
    rates = tuple(1250 * (1 + i % 4) for i in range(bands))
    initial = (1,) * n + prices + tuple(i % bands for i in range(n)) + rates
    if crossing:
        offsets = tuple(-25 if i % 2 else 26 for i in range(1, 50))
    else:
        offsets = tuple(v for i in range(1, 25) for v in (-i, i)) + (25,)
    changes = tuple(tuple((3*n+j, rate+d) for j, rate in enumerate(rates))
                    for d in offsets)
    return "order", n, initial, changes


def main():
    if len(sys.argv) != 3:
        raise SystemExit("supply trial.py then improved.py")
    direct = load("original", sys.argv[1]).direct
    improved = load("candidate", sys.argv[2]).improved
    saved = None
    counts = {}

    def check(job, report=None):
        nonlocal saved
        expected = reference(job)
        results = {"direct": direct(job), "improved": improved(job)}
        if job[0] == "order":
            results["guard"], builds, probes = guarded_order(job)
        for name, answer in results.items():
            require_exact(answer, expected, name, job)
        if saved:
            previous, oracle, old = saved
            for name, answer in old.items():
                require_exact(answer, oracle, name + " retained", previous)
        saved = job, expected, results
        jobs, frames, rows = counts.get(job[0], (0, 0, 0))
        counts[job[0]] = jobs+1, frames+len(expected), rows+len(expected)*job[1]
        if report:
            distinct = {k: len({id(f) for f in output}) for k, output in results.items()}
            row_changes = [sum(x != y for x, y in zip(a, b))
                           for a, b in zip(expected, expected[1:])]
            assert set(row_changes) == ({0} if report == "inside" else {24})
            print(report, "changed rows per batch", row_changes[0], "frame objects", distinct,
                  "guard builds", builds, "guard row prices", builds*job[1],
                  "guard interval tests", probes)

    for family in (orders, graphs, layers):
        for job in family():
            check(job)
    check(quotes(False), "inside")
    check(quotes(True), "crossing")
    check(("order", 1, (1, 2, 0, 0), ((),)))
    for tag, (jobs, frames, rows) in counts.items():
        print(tag, "jobs", jobs, "frames", frames, "row answers", rows)
    print("All comparisons passed")


if __name__ == "__main__":
    main()
