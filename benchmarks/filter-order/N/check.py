"""Check each measurement rule and all six fixed filter orders."""

import argparse
from itertools import combinations, permutations
from statistics import median
from time import perf_counter_ns

if __package__:
    from .cases import cases
else:
    from cases import cases


def _pump(row):
    rpm, degrees, first, second = row
    return abs(rpm - 1500) <= 50, degrees > 64, first - 2 <= second <= first + 2


def _weighing(row):
    target, values = row
    n = len(values)
    # Independent expression for n squared times the population variance.
    pairs = sum((x - y) ** 2 for x, y in combinations(values, 2))
    offset = sum(x - target for x in values)
    drift = sum(y - x for x, y in zip(values[:4], values[-4:]))
    return pairs <= 36 * n * n, -8 * n <= offset <= 8 * n, -48 <= drift <= 48


def _stage(row):
    ordered = [sorted(trace) for trace in row]
    return tuple(trace[-1] <= trace[0] + 20 for trace in ordered)


def _same(rows, expected):
    return len(rows) == len(expected) and all(r is e for r, e in zip(rows, expected))


def _boundaries(batches):
    speed, warm, agree = batches[0][1]
    scatter, target, settled = batches[1][1]
    span = batches[2][1][0]
    for d in (0, 1):
        # At d = 0, the 23 centered readings have sum of squares 23 * 36.
        readings = [18, -18, 9, -9, 3 + d, -3 - d] + [0] * 17
        checks = (speed([1550 + d, 0, 0, 0]), warm([0, 65 - d, 0, 0]),
                  agree([0, 0, 200, 202 + d]), scatter([0, readings]),
                  target([1000, [1008 + d] * 23]),
                  settled([0, [0] * 19 + [12, 12, 12, 12 + d]]),
                  span([[-10, 10 + d]] * 3))
        if any(result is not (d == 0) for result in checks):
            raise AssertionError("inclusive threshold error")


def _calibrate(batches):
    samples = {order: [] for order in permutations(range(3))}
    orders = list(samples)
    for shift in range(6):
        for i, j, k in orders[shift:] + orders[:shift]:
            start = perf_counter_ns()
            outputs = []
            for _, predicates, rows in batches:
                a, b, c = predicates[i], predicates[j], predicates[k]
                outputs.append([r for r in rows if a(r) and b(r) and c(r)])
            samples[i, j, k].append((perf_counter_ns() - start) / 1e6)
            del outputs
    for order, values in samples.items():
        print("".join(map(str, order)), f"{median(values):.3f} ms across all three batches")


def check(seed, timing=False):
    start = perf_counter_ns()
    batches = cases(seed)
    generation_ms = (perf_counter_ns() - start) / 1e6
    rules = [("n-pump", 20000, _pump), ("n-weighing", 5000, _weighing),
             ("n-stage", 7200, _stage)]
    if type(batches) is not list or len(batches) != 3:
        raise AssertionError("expected three batches")
    _boundaries(batches)
    for batch, duplicate, rule in zip(batches, cases(seed), rules, strict=True):
        name, predicates, rows = batch
        label, size, reference = rule
        if (type(batch) is not tuple or name != label or duplicate[0] != label or
                type(predicates) is not tuple or len(predicates) != 3 or
                type(rows) is not list or len(rows) != size or rows != duplicate[2]):
            raise AssertionError((label, "invalid batch or unstable input"))
        if any(type(r) is not list or r is other for r, other in zip(rows, duplicate[2])):
            raise AssertionError((label, "expected fresh mutable records"))
        before = rows.copy()
        expected, truth = [], []
        for i, row in enumerate(rows):
            flags = tuple(p(row) for p in predicates)
            if any(type(b) is not bool for b in flags) or flags != reference(row):
                raise AssertionError((name, i, "predicate error"))
            truth.append(flags)
            if all(flags):
                expected.append(row)
        for a, b, c in permutations(predicates):
            result = [r for r in rows if a(r) and b(r) and c(r)]
            if not _same(result, expected):
                raise AssertionError((name, "incorrect object identity or order"))
        if not _same(rows, before) or rows != duplicate[2]:
            raise AssertionError((name, "input mutated"))
        # Call counts follow from short-circuiting, independent of wall time.
        calls = [size + sum(t[a] for t in truth) + sum(t[a] and t[b] for t in truth)
                 for a, b, _ in permutations(range(3))]
        print(name, len(expected), "matches among", size, "rows, all six orders agree")
        print("  Fixed-order calls", calls)
        if name == "n-stage":
            for offset in range(0, size, 2400):
                block = truth[offset:offset + 2400]
                print("  Rejections per axis", [sum(not t[i] for t in block) for i in range(3)])
    if timing:
        print(f"Generation took {generation_ms:.3f} ms")
        _calibrate(batches)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--time", action="store_true", help="also time fixed orders")
    args = parser.parse_args()
    check(args.seed, args.time)
