"""Independent small oracles and differential checks for trial.py."""

from itertools import product

import trial


def validate(value, depth=0):
    assert depth <= 12
    if type(value) is tuple:
        for part in value:
            validate(part, depth + 1)
    elif type(value) is int:
        assert value.bit_length() <= 256
    else:
        assert type(value) is str and value.isascii()


def batch_check(solve, fees, expected, crossing):
    visited = set()

    def counted(x):
        assert x not in visited
        visited.add(x)
        return solve(x)

    got = trial._batch(counted, fees, crossing)
    assert got == expected and visited <= set(fees)
    return len(visited)


def line_tests():
    fees = (8, 0, 5, 1, 5, 4, 15, 2, 3, 6, 7, 22)
    for intercepts in product((-5, 0, 1, 8, 20), repeat=4):
        def solve(x):
            return min((a + x * b, b) for b, a in enumerate(intercepts))

        expected = tuple(map(solve, fees))
        for crossing in False, True:
            batch_check(solve, fees, expected, crossing)


def tiny_lines(kind, data):
    # Enumerate complete paths or subsets, independently of the scalar solvers.
    if kind == "route":
        paths = [(0, 0, 0)]
        while paths:
            node, cost, legs = paths.pop()
            if node == len(data):
                yield cost, legs
            else:
                for dest in range(node + 1, len(data) + 1):
                    for prev, price in data[dest - 1]:
                        if prev == node:
                            paths.append((dest, cost + price, legs + 1))
    elif kind == "cover":
        parents, costs = data
        for bits in product((0, 1), repeat=len(costs)):
            if all(bits[i] or bits[p] for i, p in enumerate(parents, 1)):
                yield sum(c * b for c, b in zip(costs, bits)), sum(bits)
    else:
        for bits in product((0, 1), repeat=len(data)):
            subset = [job for job, b in zip(data, bits) if b]
            if all(a[1] <= b[0] for a, b in zip(subset, subset[1:])):
                yield -sum(r for _, _, r in subset), sum(bits)


def tiny_jobs():
    jobs = (
        ("route", ()),
        ("route", (((0, 1),), ((0, 4), (1, 1)), ((1, 2), (2, 0), (0, 8)))),
        ("cover", ((), (0,))),
        ("cover", ((0, 0, 2, 2, 2), (8, 3, 12, 1, 1, 2))),
        ("book", ()),
        ("book", ((-1, 2, 5), (1, 2, 6), (0, 3, 10), (2, 4, 8))),
    )
    for kind, data in jobs:
        lines = tuple(tiny_lines(kind, data))
        for fees in ((), (2,), (0, 0), (7, 1, 3, 4, 0, 8, 5, 2, 6, 4, 2**100)):
            expected = tuple(min((a + b * x, b) for a, b in lines) for x in fees)
            for method in trial.direct, trial.strong, trial.optimized:
                assert method((kind, data, fees)) == expected


def main():
    line_tests()
    tiny_jobs()
    labels = trial.label()
    assert type(labels) is tuple and len(set(labels)) == len(labels) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    saved = []
    for seed in (1, 2):
        data = trial.cases(seed)
        assert type(data) is dict and tuple(data) == ("first", "second", "third", "adverse")
        for name, payload in data.items():
            kind, spec, fees = payload
            expected = trial.direct(payload)
            for item in payload, expected:
                validate(item)
                assert len(repr(item)) < 2**20
            for method in trial.strong, trial.optimized:
                result = method(payload)
                validate(result)
                assert result == expected
                saved.append((result, expected))
            solve = trial._solver(kind, spec)
            counts = [batch_check(solve, fees, expected, flag) for flag in (False, True)]
            print(seed, name, "solver calls", len(fees), *counts)
        assert data == trial.cases(seed)
    assert all(a != b for a, b in zip(trial.cases(1).values(), trial.cases(2).values()))
    assert all(old == expected for old, expected in saved)
    print("OK")


if __name__ == "__main__":
    main()
