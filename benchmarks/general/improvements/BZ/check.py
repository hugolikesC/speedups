"""Compare complete views, including immutable saved frames and value types."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import combinations, permutations, product
import sys

from improved import improved


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify(actual, expected, context):
    if type(actual) is not type(expected):
        raise AssertionError((context, "type", type(actual), type(expected)))
    if type(expected) is tuple:
        if len(actual) != len(expected):
            raise AssertionError((context, "length", len(actual), len(expected)))
        for i, (value, want) in enumerate(zip(actual, expected)):
            verify(value, want, context + (i,))
    elif actual != expected:
        raise AssertionError((context, "value", actual, expected))


def orders():
    # Stable groups with all rates changing, then repeated teardown and
    # reconstruction interleaved with changes to the underlying lines.
    n = 64
    gross = (1, 2, 4999, 5000, 9999, 10000, 10001, (1 << 32) - 1) * 8
    bands = tuple(i % 4 for i in range(n))
    initial = gross + (1,) * n + bands + (0,) * 4
    rounds = tuple(tuple((3*n + b, (t * 997 + 11*b) % 10001)
                         for b in range(4)) for t in range(1, 10))
    yield "dense", ("order", n, initial, rounds)
    edges = tuple(tuple((3*n + b, rate) for b in range(4))
                  for rate in (1, 4999, 5000, 5001, 9999, 10000, 0))
    edits = ((), ((0, 0), (n, 12), (2*n, 3), (3*n + 3, 7), (0, 17)),
             ((0, 17), (0, 11), (0, 17)), ((0, 0),), ((n, 0),),
             ((n, 1), (0, 1), (2*n, 0)), ((3*n, 73),))
    yield "mixed rates", ("order", n, initial, edges + edits + edges)
    huge = (1 << 95,) * n + (1 << 80,) * n + bands + (0,) * 4
    yield "wide", ("order", n, huge, rounds)
    yield "one line", ("order", 1, (0, 1, 0, 5000, 0),
                       ((), ((3, 10000),), ((0, 1), (3, 5000)),
                        ((2, 1), (4, 5001), (0, 5)), ((0, 0),)))
    yield "no lines active", ("order", 3, (0,) * 9 + (5000,),
                               (((9, 0),), ((1, 4), (4, 5)), ((1, 0),)))
    for peak in (3, 1023, 262143, 67108863, 4294967295):
        # Exercise five fixed-point widths, absent rows and a dormant band.
        data = (0, 0, 1, 2, 3, peak - 1, peak, peak) + (1,) * 8 + (0,) * 10
        prices = tuple(((24, d),) for d in (1, 4000, 4999, 5000, 5001, 10000, 0))
        yield ("rounding", peak), ("order", 8, data,
                                   prices + (((25, 777),), ((16, 1), (0, 2))))
    yield "repeated rebuild", ("order", n, initial, tuple(
        batch for j in range(8)
        for batch in (rounds[0], rounds[1], ((1, j + 3),))))


def layers():
    yield "hidden", ("layers", 2, (0, 255, 4, 5, 7, 9), (
        ((2, 6), (5, 8)), (), ((0, 255), (1, 0)),
        ((0, 127), (2, 255), (4, 0), (2, 128)), ((0, 0), (0, 127))))
    n = 256
    initial = tuple(range(n)) + (0,) * n + (255,) * n
    yield "all opacities", ("layers", n, initial, (
        tuple((i, 255) for i in range(n, n * 2)),
        tuple((i, 0) for i in range(n * 2, n * 3)),
        tuple((i % (3*n), (i * 57) % 256) for i in range(4 * n))))


def shuttles():
    for n in range(1, 5):
        for links in permutations(range(n)):
            state = list(links)
            batches = []
            for a, b in combinations(range(n), 2):
                state[a], state[b] = state[b], state[a]
                batches.append(((a, state[a]), (b, state[b])))
            batches.extend(((), ((0, 0), (0, n - 1)), ((0, 0),)))
            yield ("cycles", links), ("shuttle", n, links, tuple(batches))
    for links in product(range(3), repeat=3):
        batches = tuple(((i, j), (i, (j + 2) % 3))
                        for i, j in product(range(3), repeat=2))
        yield ("small graph", links), ("shuttle", 3, links, batches)
    yield "hub", ("shuttle", 128, (0,) * 128,
                  (((0, 1),), ((1, 1),), ((0, 0), (1, 0)),
                   ((8, 9), (9, 8)), ((9, 0), (8, 0))))
    yield "one frame", ("shuttle", 1, (0,), ())


def main(trial_path, rival_path):
    trial = load("trial", trial_path)
    rival = load("rival", rival_path)
    methods = (trial.strong, trial.optimized, rival.competitor, improved)
    saved = []
    for group, cases in (
        ("seed 1", trial.cases(1).items()), ("seed 2", trial.cases(2).items()),
        ("orders", orders()), ("layers", layers()), ("routes", shuttles())
    ):
        jobs = frames = answers = 0
        for name, job in cases:
            expected = trial.direct(job)
            for method in methods:
                actual = method(job)
                verify(actual, expected, (group, name, method.__name__))
            saved.append((actual, expected, (group, name, "retained")))
            jobs += 1
            frames += len(expected)
            answers += len(expected) * job[1]
        print(group, jobs, "jobs,", frames, "frames,", answers, "rows per method")
    for item in saved:
        verify(*item)
    print("All full replies, types, and saved improved views matched direct.")


if __name__ == "__main__":
    main(*sys.argv[1:])
