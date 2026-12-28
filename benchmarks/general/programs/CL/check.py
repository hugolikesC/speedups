"""Differential, boundary and representation checks for the batch interface."""

from itertools import product

import trial


def check_value(value, depth=0):
    assert depth <= 12
    if type(value) is tuple:
        for item in value:
            check_value(item, depth + 1)
    elif type(value) is int:
        assert value.bit_length() <= 256
    elif type(value) is str:
        assert value.isascii()
    else:
        assert value is None or type(value) in (bytes, bool)


def oracle(kind, data, q):
    if kind == "layout":
        ends = []
        start = 0
        while start < len(data):
            remaining = q - data[start]
            start += 1
            while start < len(data) and data[start] <= remaining:
                remaining -= data[start]
                start += 1
            ends.append(start)
        return tuple(ends)
    if kind == "trail":
        keep = [0] if data else []
        for i, (x, y) in enumerate(data[1:], 1):
            a, b = data[keep[-1]]
            if i == len(data) - 1 or (x - a) ** 2 + (y - b) ** 2 > q:
                keep.append(i)
        return tuple(keep)
    free = q
    lost = []
    for i, (service, amount) in enumerate(data):
        free = min(q, free + service)
        if amount > free:
            lost.append(i)
        else:
            free -= amount
    return q - free, tuple(lost)


def verify(payload):
    kind, data, queries = payload
    expected = tuple(oracle(kind, data, q) for q in queries)
    for method in (trial.optimized, trial.direct, trial.strong):
        actual = method(payload)
        assert actual == expected, (kind, method.__name__)
        check_value(actual)
    return expected


def small():
    domains = (("layout", (1, 2, 6)),
               ("trail", ((0, 0), (1, 2), (-2, 1))),
               ("queue", ((0, 4), (1, 0), (2, 3))))
    for kind, alphabet in domains:
        verify((kind, (), ()))
        verify((kind, alphabet, ()))
        for n in range(5):
            for data in product(alphabet, repeat=n):
                queries = (11, 0, 2, 9, 2, 4, 1, 5, 7, 3, 8, 6, 10, 11)
                verify((kind, data, queries))
                # Independently check every skipped integer before the stop.
                k = 0
                while k <= 11:
                    limit = trial._Limit(k, 12)
                    got = trial._kernel(kind)(data, limit)
                    assert k < limit.stop <= 12
                    for x in range(k, limit.stop):
                        assert got == oracle(kind, data, x)
                    k = limit.stop
    big = (1 << 255) - 1
    verify(("layout", (big, 1, 3), (big - 1, big, big + 1, big + 4)))
    verify(("queue", ((0, big), (big, 2)), (big, big, big - 1, 0)))
    verify(("trail", ((-big, 0), (big, 0), (0, 0)), (0, big, big)))


def main():
    labels = trial.label()
    assert type(labels) is tuple and len(set(labels)) == len(labels) == 4
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in labels)
    saved = []
    earlier = None
    for seed in (1, 2):
        jobs = trial.cases(seed)
        assert type(jobs) is dict and list(jobs) == ["first", "second", "third", "adverse"]
        assert trial.cases(seed) == jobs
        for name, payload in jobs.items():
            if earlier is not None:
                assert payload != earlier[name]
            check_value(payload)
            expected = verify(payload)
            assert max(len(repr(payload)), len(repr(expected))) < 1 << 20
            saved.append((trial.optimized(payload), expected))
        earlier = jobs
    small()
    assert all(a == b for a, b in saved)
    print("Seeded jobs, exhaustive small inputs and boundary checks passed")


if __name__ == "__main__":
    main()
