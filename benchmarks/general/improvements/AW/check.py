"""Compare both submissions and ordered budget bins on bounded inputs."""

import importlib.util
from itertools import combinations_with_replacement, product
import sys

from improved import improved


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def exact_types(reply):
    return type(reply) is tuple and all(
        type(ids) is tuple and all(type(i) is int for i in ids)
        for ids in reply
    )


def workloads():
    for kind, row in (
        ("packs", (1, ((1, 1),))),
        ("roads", ((1,),)),
        ("text", (12, "x")),
    ):
        yield kind + " empty rows", (kind, (), ((1, 1), (0, 0)))
        yield kind + " empty requests", (kind, (row,), ())
        yield kind + " inactive", (kind, (row,), ((0, 3), (5, 0), (-1, 2)))
        yield kind + " large quota", (kind, (row,), ((1, 2**80), (1, 0), (1, 2)))

    # Small menus include ties, repeated offers, dominance and overbuying.
    choices = tuple(product((1, 2, 3, 5), (1, 2, 4)))
    menus = tuple(combinations_with_replacement(choices, 3))
    asks = tuple((c, len(menus)) for c in range(1, 58))
    for n in range(1, 15):
        yield f"menu demand {n}", ("packs", tuple((n, m) for m in menus), asks)

    for n in (7, 31, 48, 83):
        pairs = tuple((n, m) for m in product(((3, 4), (8, 7), (101, 87)),
                                              ((1, 2), (2, 3), (5, 6), (19, 21))))
        for ceiling in (9, 43, 71, 87, 128):
            asks = ((ceiling, len(pairs)), (ceiling // 2, 1), (ceiling - 2, 9))
            yield f"two sizes {n} {ceiling}", ("packs", pairs, asks)

    offers = ((7, 7), (5, 6), (4, 5))
    yield "large demand", ("packs", tuple((n, offers) for n in (999, 1000, 1001, 1002)),
                           tuple((c, 4) for c in range(998, 1011)))
    yield "large integers", ("packs", ((19, ((2**80, 2**75), (2, 2**72))),
                                      (8, ((3, 10**28), (6, 2 * 10**28)))),
                             ((2**75, 2), (2**75 - 1, 2), (3 * 10**28, 1)))

    grid = ((1, 1, 99), (2, 99, 99), (1, 1, 1))
    rows = (((4,),), ((1, 5, 6),), ((1,), (5,), (6,)), grid, ((2, 1), (8, 2)))
    rows += tuple((t[:3], t[3:]) for t in product((1, 2, 9), repeat=6))
    yield "rectangles and trap", ("roads", rows, tuple((c, len(rows)) for c in range(37)))
    yield "uniform square", ("roads", (((1,) * 32,) * 32,), ((62, 1), (63, 1)))

    lengths = (1, 2, 6, 11, 12)
    descriptions = tuple(" ".join("!" * n for n in seq)
                         for seq in product(lengths, repeat=4))
    descriptions += tuple(" ".join(["a" * i, "Z" * j] * 24)
                          for i, j in product(lengths, repeat=2))
    for width in (12, 13, 23, 24, 37, 52):
        rows = tuple((width, s) for s in descriptions)
        yield f"wrapping {width}", ("text", rows, tuple((c, len(rows)) for c in range(1, 50)))
        yield f"uneven line caps {width}", ("text", rows[::-1],
                                            ((3, 1), (22, 55), (4, 80), (3, 0),
                                             (46, 2), (1, 7), (3, 12), (19, 31)))

    # Different orders of completion, ties, zeros, and caps that never fill.
    for costs in ((1, 3, 2, 1, 4), (4, 3, 2, 1), (1, 2, 3, 4), (2,) * 6):
        rows = tuple(((v,),) for v in costs)
        for k in product((0, 1, 3, 7), repeat=4):
            asks = tuple(zip((4, 2, 1, 3), k)) + ((2, 1), (3, 0), (-8, 2))
            yield f"retirement {costs} {k}", ("roads", rows, asks)

    yield "shared prefixes", ("packs", ((1, ((1, 1),)),) * 96,
                              tuple((c, 64) for c in range(1, 129)))
    yield "buried budget", ("packs", ((10, ((10, 10),)),) + ((10, ((3, 3), (7, 7))),) * 95,
                           ((1, 1), (10, 1), (100, 96)))
    yield "uneven demand", ("roads", tuple(((v,),) for v in range(128, 0, -1)),
                             tuple((c, 1) for c in range(1, 128)) + ((128, 128),))
    rows = tuple((((37 * i % 53) + 1,),) for i in range(180))
    asks = tuple((c, c % 6 + 1) for c in range(1, 52)) + ((52, 147), (52, 5), (5, 1))
    yield "interleaved uneven demand", ("roads", rows, asks)


def membership_counts(asks, reply):
    longest = {}
    for (cap, _), ids in zip(asks, reply):
        if len(ids) > len(longest.get(cap, ())):
            longest[cap] = ids
    return sum(map(len, longest.values())), len(set().union(*longest.values()))


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: check.py trial.py competitor.py")
    trial = load("original", sys.argv[1])
    rival = load("rival", sys.argv[2])
    methods = (trial.strong, trial.optimized, rival.competitor, improved)
    failures = 0
    jobs = 0

    def check(name, payload):
        nonlocal failures, jobs
        jobs += 1
        expected = trial.direct(payload)
        if not exact_types(expected) or len(expected) != len(payload[2]):
            raise AssertionError((name, "direct", "invalid reply type or count"))
        for fn in methods:
            try:
                actual = fn(payload)
                if not exact_types(actual) or len(actual) != len(expected):
                    raise AssertionError("invalid reply type or count")
                if actual != expected:
                    j = next(i for i, pair in enumerate(zip(actual, expected)) if pair[0] != pair[1])
                    raise AssertionError((j, payload[2][j], expected[j], actual[j]))
            except Exception as error:
                failures += 1
                print("FAILED", name, fn.__name__, repr(error))
        if name.startswith("seed") or name in {"shared prefixes", "buried budget", "uneven demand"}:
            print(name, *membership_counts(payload[2], expected))

    print("job, total IDs at maximum quotas per cap, distinct returned IDs")
    for seed in (1, 2):
        for name, payload in trial.cases(seed).items():
            check(f"seed {seed} {name}", payload)
            kind, rows, requests = payload
            check(f"reversed {seed} {name}", (kind, rows[::-1], requests[::-1]))
    for name, payload in workloads():
        check(name, payload)
    print(jobs, "jobs,", failures, "mismatches or exceptions")
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
