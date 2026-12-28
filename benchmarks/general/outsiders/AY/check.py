"""Run with python3 -B check.py path/to/trial.py."""

import importlib.util
from sys import argv

from workloads import cases, label, special


def reference(payload):
    tag, sources, requests = payload
    assert tag == "line"
    results = []
    for i, n in requests:
        first, last, span = sources[i]
        times = []
        for j in range(n):
            # Divide the exact interpolation of both anchors, then round.
            whole, part = divmod((span - j) * first + j * last, span)
            times.append(whole + int(2 * part >= span))
        results.append(tuple(times))
    return tuple(results)


def verify(payload, methods, saved):
    tag, sources, requests = payload
    assert type(payload) is tuple and type(tag) is str
    assert type(sources) is type(requests) is tuple
    for src in sources:
        assert type(src) is tuple and len(src) == 3 and src[2] > 0
        assert all(type(x) is int and x.bit_length() <= 256 for x in src)
    for query in requests:
        assert type(query) is tuple and all(type(x) is int for x in query)
        i, n = query
        assert 0 <= i < len(sources) and 0 <= n <= sources[i][2] + 1
    expected = reference(payload)
    assert max(len(repr(payload)), len(repr(expected))) < 1 << 20
    for method in methods:
        result = method(payload)
        assert type(result) is tuple
        assert all(type(t) is tuple and all(type(x) is int for x in t) for t in result)
        assert result == expected, (method.__name__, payload, result, expected)
        saved.append((result, expected))


def edges():
    yield "line", (), ()
    yield "line", ((12, 5, 1),), ((0, 0), (0, 2), (0, 1), (0, 0))
    yield ("line", ((8, 10, 4), (1, -1, 4), (-9, -9, 6), (3, 99, 8)),
           ((1, 3), (0, 5), (2, 7), (1, 5), (3, 0), (0, 5)))
    yield ("line", ((2, 102, 12), (107, 307, 24), (11, -37, 8)),
           ((0, 1), (1, 25), (2, 9), (0, 13), (1, 11), (0, 2)))
    # Mix short prefixes and complete clocks, odd and even denominators,
    # increasing and decreasing times, and repeated queries.
    for width in range(1, 14):
        sources = tuple((7, 7 + rise, width) for rise in range(-15, 16))
        queries = tuple((i, n) for i in range(len(sources))
                        for n in (width // 2, width + 1, 0, 1, 2, width))
        yield "line", sources, queries


def main(path):
    spec = importlib.util.spec_from_file_location("reviewed_trial", path)
    target = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(target)
    methods = (special, target.direct, target.strong, target.optimized)
    names = label()
    assert type(names) is tuple and len(set(names)) == len(names) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    saved = []
    earlier = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, payload in jobs.items():
            if earlier:
                assert earlier[name][1] != payload[1] and earlier[name][2] != payload[2]
            verify(payload, methods, saved)
            print(seed, name, len(payload[1]), "clips,", len(payload[2]), "requests,",
                  sum(n for _, n in payload[2]), "timestamps")
        earlier = jobs
    for payload in edges():
        verify(payload, methods, saved)
    assert all(actual == expected for actual, expected in saved)
    print(len(saved), "complete ordered replies passed")


if __name__ == "__main__":
    main(argv[1])
