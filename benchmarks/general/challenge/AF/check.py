"""Run with the reviewed trial.py path as the only argument."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random
from sys import argv

from competitor import competitor


def exact(got, want):
    assert type(got) is tuple and len(got) == len(want)
    assert all(type(a) is type(b) and a == b for a, b in zip(got, want)), (got, want)


def fixtures(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    for _ in range(40):
        n = draw(10) + 1
        graph = tuple(tuple((j, draw(14), draw(6))
                            for j in range(i + 1, n) if draw(3))
                      for i in range(n))
        jobs = tuple((s, s + 1 + draw(6), draw(9))
                     for s in (draw(30) for _ in range(draw(20))))
        samples = tuple(draw(21) - 10 for _ in range(draw(40)))
        queries = tuple(draw(17) for _ in range(draw(25)))
        yield "route", graph, queries
        yield "schedule", jobs, queries
        yield "signal", samples, queries


def boundaries():
    # Equal fares through different intermediates, in increasing capacity order.
    m = 64
    paths = (tuple((i, i, 1) for i in range(1, m + 1)),)
    paths += tuple(((m + 1, i, 1),) for i in range(1, m + 1)) + ((),)
    yield "route", paths, tuple(range(1, m + 1))
    cap = (1 << 64) - 1
    q = (cap, 0, 1, 4, 2, 0, 3, cap - 1)
    graph = (((1, 0, 0), (1, cap, cap), (2, 4, 3), (2, 3, 3)),
             ((2, cap, cap),), ())
    for queries in ((), (0,), (cap,), q):
        yield "route", ((),), queries
        yield "route", ((), ()), queries
        yield "route", graph, queries
        yield "schedule", (), queries
        yield "schedule", ((0, 1, cap), (1, 4, cap), (0, 4, 0),
                           (4, cap, 1), (1, 4, cap)), queries
        yield "signal", (), queries
        yield "signal", (cap, -cap, cap, cap, 0, 3, 1), queries
    for samples in product((-2, 0, 1), repeat=5):
        yield "signal", samples, q
    for jobs in product(((0, 1, 1), (1, 3, 1), (3, 4, 0), (4, 5, 2)), repeat=4):
        yield "schedule", jobs, q


def main(path):
    spec = spec_from_file_location("reviewed", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)

    def check(payload):
        want = trial.direct(payload)
        answer = competitor(payload)
        exact(answer, want)
        exact(trial.strong(payload), want)
        exact(trial.optimized(payload), want)
        return answer, want

    saved = []
    for seed in (1, 2):
        jobs = trial.cases(seed)
        assert tuple(jobs) == ("first", "second", "third", "adverse")
        for payload in jobs.values():
            saved.append(check(payload))
            kind, data, q = payload
            check((kind, data, q[::-1] + q[:2]))
        for payload in fixtures(seed):
            check(payload)
    for payload in boundaries():
        check(payload)
    for answer, expected in saved:
        exact(answer, expected)
    print("ok")


if __name__ == "__main__":
    if not __debug__ or len(argv) != 2:
        raise SystemExit("usage: python3 -B check.py path/to/trial.py")
    main(argv[1])
