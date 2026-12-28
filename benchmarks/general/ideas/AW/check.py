"""Check ordered replies, stopping points and which oracle calls were necessary."""

from itertools import product

from experiment import Router, examples


def check(values, intervals, batches):
    resolved, inspected = [], []

    def cost(i):
        resolved.append(i)
        return values[i]

    def bound(i):
        inspected.append(i)
        return intervals[i]

    obj = Router(len(values), cost, bound)
    saved, needed, visited = [], set(), set()
    for batch in batches:
        expected, lengths = [], []
        for cap, quota in batch:
            ids, length = [], 0
            for i, value in enumerate(values):
                if len(ids) == quota:
                    break
                length += 1
                visited.add(i)
                lo, hi = intervals[i]
                if lo <= cap < hi:
                    needed.add(i)
                if value <= cap:
                    ids.append(i)
            expected.append(tuple(ids))
            lengths.append(length)
        reads = obj.counts["reads"]
        answer = obj.route(batch)
        assert answer == tuple(expected), (values, intervals, batch, answer, expected)
        assert type(answer) is tuple and all(type(a) is tuple for a in answer)
        if len(values) > 1 and len(batch) > 1:
            assert obj.counts["reads"] - reads == max(lengths)
        assert set(resolved) == needed and len(resolved) == len(needed)
        assert set(inspected) == visited and len(inspected) == len(visited)
        assert obj.counts["tests"] <= obj.counts["reads"] + obj.counts["append"]
        saved.append((answer, tuple(expected)))
    del obj
    assert all(a == b for a, b in saved)


def main():
    choices = tuple(product((-2, -1, 0, 1), (0, 1, 2)))
    trials = 0
    for values in product((-1, 0, 1), repeat=2):
        for tight in product((False, True), repeat=2):
            bounds = tuple((x, x) if t else (-1, 1) for x, t in zip(values, tight))
            for batch in product(choices, repeat=2):
                check(values, bounds, (batch, batch[::-1], ((0, 2),)))
                trials += 1

    waves = ((), ((3, 0),), ((-4, 1), (8, 1), (0, 3), (3, 1), (0, 1)),
             ((3, 10**50), (0, 0), (-1, 4), (4, 2)), ((2, 4),))
    for n in range(5):
        for values in product((-2, 0, 3), repeat=n):
            check(values, tuple((min(x, -1), max(x, 2)) for x in values), waves)
            trials += 1

    for _, n, cost, bound, batches, _ in examples():
        values = tuple(map(cost, range(n)))
        intervals = tuple(map(bound, range(n)))
        assert all(lo <= value <= hi for (lo, hi), value in zip(intervals, values))
        check(values, intervals, batches)
    print(trials, "synthetic streams and all five demonstrations passed.")


if __name__ == "__main__":
    main()
