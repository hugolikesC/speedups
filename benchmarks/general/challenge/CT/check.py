"""Pass the path of the batch pricing trial as the sole argument."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

import competitor as rival


def require(ok):
    if not ok:
        raise AssertionError("pricing check failed")


def exact(actual, expected):
    require(type(actual) is tuple and actual == expected)
    for row in actual:
        require(type(row) is tuple and len(row) == 2)
        require(type(row[0]) is int and type(row[1]) is int)


def brute(payload):
    kind, data, fees = payload
    if kind == "route":
        paths = [[(0, 0)]]
        for edges in data:
            paths.append([(a + cost, b + 1) for v, cost in edges for a, b in paths[v]])
        plans = paths[-1]
    elif kind == "cover":
        parents, costs = data
        plans = [(sum(c for c, on in zip(costs, mask) if on), sum(mask))
                 for mask in product((0, 1), repeat=len(costs))
                 if all(mask[i] or mask[p] for i, p in enumerate(parents, 1))]
    else:
        plans = []
        for mask in product((0, 1), repeat=len(data)):
            chosen = [j for j, on in zip(data, mask) if on]
            if all(a[1] <= b[0] for a, b in zip(chosen, chosen[1:])):
                plans.append((-sum(t[2] for t in chosen), len(chosen)))
    return tuple(min((a + b * f, b) for a, b in plans) for f in fees)


def toys():
    fees = (6, 0, 2, 4, 1, 1, 3, 5, 8, 13, 21)
    for kind, data in (("route", ()), ("book", ()), ("cover", ((), (0,)))):
        for batch in ((), (0,), (9, 9), fees):
            yield kind, data, batch
    for a, b, c, d, e in product((-2, 0, 5), repeat=5):
        yield "route", (((0, a),), ((0, b), (1, c)), ((0, d), (2, e))), fees
        jobs = ((-2, 0, a), (-2, 1, b), (0, 1, c), (1, 2, d), (1, 3, e))
        yield "book", jobs, fees
    for parents in product(range(1), range(2), range(3), range(4)):
        for costs in product((0, 4), repeat=5):
            yield "cover", (parents, costs), fees
    yield "cover", ((0, 1, 1, 1, 0, 5, 5), (0, 9, 1, 1, 1, 5, 1, 1)), fees
    yield "cover", ((0, 1, 0, 2), (-8, -1, 4, 12, -5)), fees
    yield "book", ((-1, 0, -1), (0, 1, 0), (1, 3, 3), (3, 4, 3)), fees
    big = 1 << 180
    yield "route", (((0, -big),), ((0, 0), (1, 0))), (big, 0, big - 1, big + 1)


def probes(target, case, expected):
    kind, data, fees = case
    calls = [0, 0]
    submitted = target._solver(kind, data)

    def integer(x):
        calls[0] += 1
        return submitted(x)

    if kind == "cover":
        core = rival._tree(*data)
        size = len(data[1])
    else:
        core = rival._routes(data) if kind == "route" else rival._bookings(data)
        size = len(data)

    def rational(scale, charge):
        calls[1] += 1
        return core(scale, charge)

    exact(target._batch(integer, fees, True), expected)
    exact(rival._support(rational, size, fees), expected)
    return tuple(calls)


def main(path):
    spec = spec_from_file_location("pricing_trial", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []
    print("seed case requests unique_fees target_solves generic_support_solves")
    for seed in (1, 2):
        for name, case in target.cases(seed).items():
            expected = target.direct(case)
            for method in (target.strong, target.optimized, rival.competitor):
                answer = method(case)
                exact(answer, expected)
                saved.append((answer, expected))
            print(seed, name, len(case[2]), len(set(case[2])), *probes(target, case, expected))

    count = 0
    for case in toys():
        expected = brute(case)
        exact(rival.competitor(case), expected)
        exact(target.optimized(case), expected)
        count += 1

    # A strictly rational winner and an exact three-way tie.
    for plans in (((0, 6), (1, 4), (3, 1)), ((0, 6), (4, 4), (10, 1))):
        def oracle(scale, charge):
            return min(a * scale + b * charge for a, b in plans)

        for fees in ((0, 8), (8, 0, 1), (1, 0, 1, 3, 2, 5, 8)):
            expected = tuple(min((a + b * x, b) for a, b in plans) for x in fees)
            exact(rival._support(oracle, 6, fees), expected)
    for actual, expected in saved:
        exact(actual, expected)
    print("All checks passed, including", count, "enumerated jobs.")


if __name__ == "__main__":
    main(sys.argv[1])
