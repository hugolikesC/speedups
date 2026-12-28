"""Bounded differential checks for the three integer-limit contracts."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

from improved import improved


def load(name, source):
    spec = spec_from_file_location(name, source)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def exact(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(exact(x, y) for x, y in zip(a, b))
    return a == b


def verify(payload, trial, rival):
    expected = trial.direct(payload)
    for method in (trial.strong, trial.optimized, rival.competitor, improved):
        answer = method(payload)
        if not exact(answer, expected):
            raise AssertionError((method.__name__, payload, expected, answer))
    return expected


def shared(a, b):
    k = 0
    while k < min(len(a), len(b)) and a[k] == b[k]:
        k += 1
    return k


def route_counts(kind, answers):
    """Infer loop work from the common prefixes of successive exact paths."""
    prior = ()
    destinations = {}
    full = resumed = resolutions = one_more = 0
    for answer in answers:
        path = answer if kind == "layout" else answer[1:]
        if path == prior:
            continue
        full += len(path)
        resumed += len(path) - shared(prior, path)
        i = 0
        for j in path:
            old = destinations.get(i)
            if j != old:
                resolutions += 1
                if old is not None:
                    assert j > old
                    one_more += j == old + 1
                destinations[i] = j
            i = j
        prior = path
    print("route visits, whole / resumed", full, resumed,
          "edge resolutions", resolutions,
          "layout bisections", resolutions - one_more if kind == "layout" else "-")
    return full, resumed


class CountedEvents(tuple):
    """A second, instrumented run counts reads of individual events."""

    def __getitem__(self, i):
        self.reads += 1
        return super().__getitem__(i)

    def __iter__(self):
        for element in super().__iter__():
            self.reads += 1
            yield element


def queue_counts(data, queries, answers, original, trial, rival):
    # A reset run is replayed exactly when its rejection indices change.
    # In that case its first differing old rejection is now accepted.
    starts = [0] + [i for i, (s, _) in enumerate(data) if i and s >= max(queries)]
    full = resumed = 0
    for start, end in zip(starts, starts[1:] + [len(data)]):
        prior = None
        for _, dropped in answers:
            now = tuple(i for i in dropped if start <= i < end)
            if now != prior:
                full += end - start
                if prior is None:
                    resumed += end - start
                else:
                    changed = prior[shared(prior, now)]
                    resumed += end - changed - 1
                prior = now
    # Only the rival copies events into a different structure. Account
    # separately for its initial reads and the work on those copies.
    reads = []
    for method in (trial.direct, trial.strong, trial.optimized, rival.competitor, improved):
        counted = CountedEvents(data)
        counted.reads = 0
        assert exact(method(("queue", counted, queries)), original)
        reads.append(counted.reads)
    assert reads[-2:] == [len(data), resumed], (reads, len(data), resumed)
    print("queue input reads, direct / strong / optimized / rival / resumed",
          *reads, "additional rival replay", full)
    return (*reads[:3], reads[3] + full, resumed)


def report(payload, original, trial, rival):
    kind, data, queries = payload
    ordered = dict(zip(queries, original))
    answers = [ordered[q] for q in sorted(ordered)]
    if kind == "queue":
        return queue_counts(data, queries, answers, original, trial, rival)
    return route_counts(kind, answers)


def edges():
    for kind, records, depth in (
        ("layout", (1, 2, 4), 4),
        ("trail", ((0, 0), (-1, 1), (2, 0)), 5),
        ("queue", ((0, 0), (0, 1), (0, 3), (1, 1), (2, 0), (5, 2), (6, 7)), 4),
    ):
        for queries in ((), (0,), (0, 0), (1, 0, 9, 2, 1)):
            yield kind, (), queries
            yield kind, records, queries
        for length in range(depth + 1):
            for data in product(records, repeat=length):
                yield kind, data, (5, 1, 3, 4, 0, 2, 3)

    big = 10 ** 80
    yield "layout", (big, 1, 1, big, 2), (big + 2, 0, big, big + 1, 2 * big + 4)
    yield "layout", (1, 1, 7, 1, 2, 7, 2), (1, 55, 3, 7, 10, 9, 3)
    yield "layout", (1,) * 64, tuple(range(65, -1, -1))
    yield "trail", ((0, 0), (big, 1), (-big, 1), (0, 0)), (big**2, big**2 + 1, 0)
    yield "trail", ((0, 0), (3, 4), (1, 1), (-3, -4), (3, 4), (0, 0)), (
        101, 24, 25, 50, 0, 24, 99, 100)
    yield "trail", ((0, 0), (1, -2), (-3, 5), (3, -7)) * 12, (0, 1, 5, 8, 73, 180, 300)
    yield "queue", ((0, big), (1, 2), (big, 0), (1, big)), (0, big, big + 1, big - 1)
    yield "queue", ((0, 1), (0, 2), (5, 1), (0, 4), (5, 0), (1, 0)) * 5, (
        0, 3, 4, 5, 2, 1, 3)
    yield "queue", ((0, 8), (0, 2), (0, 1), (2, 1), (10, 0), (0, 1)), (1, 10, 0, 9)
    yield "queue", tuple((0, 1 << k) for k in reversed(range(6))), tuple(range(64))


def main():
    if len(sys.argv) != 3:
        raise SystemExit("Pass trial.py and competitor.py as the two arguments")
    trial = load("original", sys.argv[1])
    rival = load("challenger", sys.argv[2])
    saved = []
    for seed in (1, 2):
        for name, payload in trial.cases(seed).items():
            expected = verify(payload, trial, rival)
            saved.append((improved(payload), expected))
            print(seed, name, end="  ")
            report(payload, expected, trial, rival)

    count = 0
    for payload in edges():
        verify(payload, trial, rival)
        count += 1

    m, k = 256, 16
    long_prefix = ("queue", ((0, m), (0, k + 1)) + ((1, 1),) * m + ((0, 1),) * k,
                   tuple(range(m, m + k + 1)))
    adverse = ("queue", tuple((0, x) for x in range(65, 1, -1)), (0, 1, 65))
    for label, job, work in (
        ("late changes", long_prefix, (4658, 4898, 4904, 4932, 394)),
        ("early change", adverse, (192, 252, 128, 192, 127)),
    ):
        expected = verify(job, trial, rival)
        print(label, end="  ")
        observed = report(job, expected, trial, rival)
        assert observed == work, (label, observed, work)
    assert all(exact(a, b) for a, b in saved)
    print("Passed", len(saved), "visible batches,", count,
          "edge batches and two queue families. Saved replies unchanged.")


if __name__ == "__main__":
    main()
