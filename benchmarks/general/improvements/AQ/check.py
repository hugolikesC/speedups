"""Differential tests. Pass the two reviewed modules in original, rival order."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import combinations_with_replacement, product
import sys

from improved import improved


MAX = (1 << 256) - 1


def load(name, path):
    # Only use the inspected, trusted source files. Import executes Python.
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def same(a, b):
    if type(a) is not type(b):
        raise AssertionError((type(a), type(b)))
    if type(a) is tuple:
        if len(a) != len(b):
            raise AssertionError((len(a), len(b)))
        for left, right in zip(a, b):
            same(left, right)
    elif type(a) is not int or a != b:
        raise AssertionError((a, b))


class Counted:
    """Extra diagnostic rerun only. Count sample reads or edge inspections."""

    def __init__(self, data, counter):
        self.data = data
        self.counter = counter

    def __len__(self):
        return len(self.data)

    def __iter__(self):
        for item in self.data:
            self.counter[0] += 1
            yield item

    def __getitem__(self, i):
        item = self.data[i]
        self.counter[0] += 1
        return item


def inspections(method, job, expected):
    kind, data, queries = job
    reads = [0]
    if kind == "sensor":
        counted = Counted(data, reads)
    else:
        counted = tuple(Counted(row, reads) for row in data)
    same(method((kind, counted, queries)), expected)
    return reads[0]


def small_cases():
    sweep = (2, 0, MAX, 3, 1, 6, 4, 5, 8, 7, 0, 3)
    for n in range(5):
        for widths in product((1, 2, 4), repeat=n):
            yield "wrap", widths, sweep
        for values in product((-3, 0, 2), repeat=n):
            yield "sensor", values, sweep
        for stamps in combinations_with_replacement((0, 1, 3, MAX), n):
            yield "asof", stamps, sweep

    # All simple directed three-vertex graphs with each edge absent or
    # assigned one of two fees. Reverse the priority of competing arcs too.
    for options in product((None, 1, 4), repeat=6):
        graph = []
        for v in range(3):
            others = [u for u in range(3) if u != v]
            graph.append(tuple((u, f) for u, f in zip(others, options[2*v:2*v+2])
                               if f is not None))
        yield "route", tuple(graph), sweep
        yield "route", tuple(row[::-1] for row in graph), sweep

    # Competing parents, back edges and a second chance to reach the
    # target in the same row, on both sides of the other outgoing arcs.
    for a, b, c, d, e, f in product((0, 2, 5), repeat=6):
        graph = (((1, a), (2, b), (1, 1)), ((2, 3), (4, c), (3, d), (4, 4)),
                 ((1, e), (3, f), (4, 2)), ((0, 1), (4, 0)), ())
        yield "route", graph, sweep

    for op, data in (("wrap", ()), ("sensor", ()), ("route", ((),)), ("asof", ())):
        yield op, data, ()
    yield "wrap", (MAX + 1, 1, MAX - 1, MAX, 1), (0, MAX, 1, MAX - 1)
    yield "sensor", (-MAX, 0, MAX, -MAX, -MAX, 0), (MAX, MAX - 1, 0, 1, MAX)
    yield "asof", (0, 0, 0), sweep
    yield "asof", (5,) * 64, sweep
    yield "asof", (1, 1, 1, MAX, MAX), sweep
    yield "route", (((0, 0),),), sweep
    yield "route", (((1, MAX), (0, 0)), ((0, 0), (2, 0)), ()), sweep
    yield "route", (((1, 0),), ((0, 0), (1, 0)), ()), sweep
    yield "wrap", (100,) * 10, (100, 200, 300, 400) + tuple(range(500, 528))


def challenges():
    # Two alternative paths swap order even though a cheaper parallel arc
    # keeps the same destination accessible.
    parallel = (((1, 10), (2, 4), (1, 1)), ((3, 0),), ((3, 0),), ())
    yield "parallel", ("route", parallel, (1, 10, 4, 0, 9, MAX, 3))

    # Large stable discovery prefix and a changing choice of exit.
    chain = tuple(((v + 1, 0),) for v in range(192))
    hub = tuple((193 + j, 2 * (40 - j)) for j in range(40))
    graph = chain + (hub,) + (((233, 0),),) * 40 + ((),)
    yield "hub", ("route", graph, tuple(range(0, 82, 2)) * 2)

    # The path stays the same while rejected arcs to unrelated vertices
    # repeatedly become affordable. This exercises overlapping certificates.
    star = (tuple((i, i) for i in range(1, 82)) + ((82, 0),),) + ((),) * 82
    yield "distractors", ("route", star, tuple(range(82)) + (0, 60, MAX))
    # An early branch fails on almost every new setting.
    fees = tuple((i, i) for i in range(1, 51))
    tail = tuple(((51, 0),) for _ in range(50))
    yield "early-branch", ("route", (fees[::-1],) + tail + ((),), tuple(range(1, 51)))

    queries = tuple(range(144, 288))
    yield "late-jump", ("sensor", (0,) * 384 + tuple(range(1, 289)), queries * 2)
    yield "scrambled", ("sensor", tuple(range(289)),
                        tuple(144 + i * 43 % 144 for i in range(144)) + queries)
    yield "early-jump", ("sensor", tuple(range(512)), tuple(range(48)))
    yield "cold-ramp", ("sensor", tuple(range(512)), (511,))
    yield "narrow-lines", ("wrap", (500,) * 144 + tuple(range(1, 65)),
                           tuple(range(1, 130)) * 2)
    yield "timestamp-ties", ("asof", (0,) * 64 + (3, 3, 5, MAX),
                              (MAX, 0, 1, 2, 3, 4, 5, 6, MAX - 1) * 5)


def main(original_path, rival_path):
    trial = load("trial", original_path)
    rival = load("rival", rival_path)
    methods = (trial.direct, trial.strong, trial.optimized, rival.competitor, improved)
    print("Read counts for sensor and route in order", *(m.__name__ for m in methods))
    jobs = replies = 0

    def check(job, title=""):
        nonlocal jobs, replies
        expected = methods[0](job)
        assert type(expected) is tuple and len(expected) == len(job[2])
        if title == "parallel":
            a, b = (0, 1, 3), (0, 2, 3)
            same(expected, (a, a, b, (), b, a, a))
        for method in methods[1:]:
            actual = method(job)
            try:
                same(expected, actual)
            except AssertionError as exc:
                raise AssertionError((title, method.__name__, job)) from exc
        jobs += 1
        replies += len(expected)
        if title:
            print(title, job[0], "queries", len(expected), "distinct", len(set(expected)),
                  end=" ")
            if job[0] in ("route", "sensor"):
                print("reads", *(inspections(m, job, expected) for m in methods))
            else:
                print()

    for seed in (1, 2):
        for job in trial.cases(seed).values():
            check(job, "seed " + str(seed))
    for job in small_cases():
        check(job)
    for name, job in challenges():
        check(job, name)
    print("ok", jobs, "jobs", replies, "replies per method")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("expected original module and rival module")
    main(*sys.argv[1:])
