"""Run with python3 -B check.py path/to/trial.py after inspecting that file."""

import importlib.util
from pathlib import Path
import sys

from competitor import competitor


def reference(payload):
    kind, versions, requests = payload
    results = []
    for key, a, b in requests:
        data = versions[key]
        if kind == "sum":
            result = sum(data[i] for i in range(a, b))
        elif kind == "recent":
            result = any(data[i] == b for i in range(a, len(data)))
        else:
            result = a
            for _ in range(b):
                result = data[result]
        results.append(result)
    return tuple(results)


def exact(actual, expected):
    assert type(actual) is tuple and actual == expected
    assert all(type(a) is type(b) for a, b in zip(actual, expected))


def boundaries():
    for kind in ("sum", "recent", "walk"):
        yield kind, (), ()
    versions = ((), (3, -2, 3, 1, -2), (1 << 80, -(1 << 80), 1))
    intervals = tuple((k, a, b) for k, v in enumerate(versions)
                      for a in range(len(v) + 1) for b in range(a, len(v) + 1))
    suffixes = tuple((k, a, x) for k, v in enumerate(versions)
                     for a in range(len(v) + 1) for x in (3, -2, 1, 9, 1 << 80))
    yield "sum", versions, intervals * 3
    yield "recent", versions, suffixes * 3
    for n in (1, 2, 15, 16, 127, 255, 256, 257, 301):
        cycle = tuple((i + 1) % n for i in range(n))
        tail = tuple(min(i + 1, n - 1) for i in range(n))
        # Cross the build threshold for both versions before trying every count.
        warm = ((0, 0, 255), (1, n - 1, 255)) * 40
        queries = tuple((key, (t * 17) % n, t) for t in range(256) for key in (0, 1))
        yield "walk", (cycle, tail), warm + queries


def paired_work(versions, requests):
    # Equal paired exposures cancel at the single-resident gate.
    assert all(i == 0 and j == 1 and (a, b) == (c, d)
               for (i, a, b), (j, c, d) in zip(requests[::2], requests[1::2]))
    volume = sum(b - a for _, a, b in requests)
    scanned = built = indexed = 0
    budget = list(map(len, versions))
    for k, a, b in requests:
        if budget[k] >= 0:
            budget[k] -= b - a
            if budget[k] >= 0:
                scanned += b - a
                continue
            built += len(versions[k])
        indexed += 1
    print("paired exposure | total, direct part, build rows, indexed replies",
          volume, scanned, built, indexed)


def main(path):
    spec = importlib.util.spec_from_file_location("reviewed_trial", Path(path))
    target = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []
    for seed in (1, 2):
        cases = target.cases(seed)
        assert tuple(cases) == ("first", "second", "third", "adverse")
        for name, payload in cases.items():
            expected = reference(payload)
            for method in (target.direct, target.strong, target.optimized, competitor):
                exact(method(payload), expected)
            saved.append((competitor(payload), expected))
            kind, versions, requests = payload
            exact(competitor((kind, versions, requests[::-1])), expected[::-1])
            print(seed, name, len(expected))
            if name == "adverse":
                paired_work(versions, requests)
    for payload in boundaries():
        expected = reference(payload)
        actual = competitor(payload)
        exact(actual, expected)
        saved.append((actual, expected))
    for actual, expected in saved:
        exact(actual, expected)
    print("OK", len(saved), "saved outputs")


if __name__ == "__main__":
    main(sys.argv[1])
