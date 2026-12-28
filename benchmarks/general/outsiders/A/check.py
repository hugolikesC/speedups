"""Check every revision with a forward graph traversal and a label packing oracle."""

from bisect import bisect_right
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ValueError(path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


def snapshots(job):
    require(type(job) is tuple and len(job) == 4, "job")
    operation, count, initial, batches = job
    require(operation == "schedule" and type(count) is int and count > 0, "operation")
    require(type(initial) is tuple and type(batches) is tuple, "job structure")

    def valid(row):
        require(type(row) is tuple and len(row) == 3, row)
        require(all(type(x) is int for x in row), row)
        end, start, score = row
        require(0 <= start < end < count and score >= 0, row)

    prior = 0
    for row in initial:
        valid(row)
        require(prior <= row[0], "destination order")
        prior = row[0]
    yield initial
    state = list(initial)
    for batch in batches:
        require(type(batch) is tuple, "batch")
        for write in batch:
            require(type(write) is tuple and len(write) == 2, write)
            i, replacement = write
            require(type(i) is int and 0 <= i < len(state), i)
            valid(replacement)
            require(initial[i][0] == replacement[0], "changed destination")
            state[i] = replacement
        yield tuple(state)


def graph(count, rows):
    outgoing = [[] for _ in range(count)]
    for end, start, weight in rows:
        outgoing[start].append((end, weight))
    best = [0] * count
    for start, edges in enumerate(outgoing):
        for end, weight in edges:
            best[end] = max(best[end], best[start] + weight)
    return tuple(best)


def layout(count, rows):
    # Ignore empty columns. Process actual labels as weighted intervals.
    edges = set(rows)
    require(all((v, v - 1, 0) in edges for v in range(1, count)), "missing skip")
    ends, best = [], [0]
    for end, start, weight in sorted(rows):
        if weight:
            compatible = bisect_right(ends, start)
            best.append(max(best[-1], best[compatible] + weight))
            ends.append(end)
    return tuple(best[bisect_right(ends, width)] for width in range(count))


def edges():
    yield "isolated", ("schedule", 1, (), ((), ()))

    # At width four, one wide label competes with two touching short ones.
    rows = ((1, 0, 0), (2, 1, 0), (2, 0, 4), (3, 2, 0), (4, 3, 0),
            (4, 1, 7), (4, 2, 4), (5, 4, 0), (6, 5, 0), (6, 4, 5))
    edits = (((5, (4, 1, 9)),), ((2, (2, 0, 8)), (6, (4, 0, 1))),
             ((6, (4, 2, 5)), (6, (4, 2, 8)), (9, (6, 3, 11))))
    yield "touching", ("schedule", 7, rows, edits)

    # General schedules can edit the copy edges themselves.
    chain = tuple((v, v - 1, 0) for v in range(1, 25))
    edits = (
        ((0, (1, 0, 5)),),
        ((19, (20, 1, 9)), (6, (7, 0, 4))),
        ((19, (20, 18, 3)), (19, (20, 19, 0))),
        tuple((v - 1, (v, 0, v % 7)) for v in range(1, 25)),
        tuple(enumerate(chain)), (), ((22, (23, 5, 11)),),
    )
    yield "split and restore", ("schedule", 25, chain, edits)

    rows = ((2, 0, 7), (3, 2, 0), (3, 0, 7), (5, 4, 0),
            (6, 5, 0), (8, 1, 23), (8, 7, 23))
    edits = (((3, (5, 3, 2)),), ((0, (2, 1, 0)), (6, (8, 6, 40))),
             ((6, (8, 6, 40)),), ((3, (5, 4, 0)),))
    yield "missing destinations and ties", ("schedule", 10, rows, edits)


def main(path):
    target = load("trial_under_test", path)
    app = load("application", Path(__file__).with_name("workloads.py"))
    methods = (target.direct, target.strong, target.optimized, app.special)
    labels = app.label()
    require(type(labels) is tuple and len(labels) == 2, "labels")
    require(all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels), labels)
    saved = []

    def verify(name, job, chart=False):
        require(len(repr(job).encode("ascii")) <= 2**20, "payload size")
        states = tuple(snapshots(job))
        expected = tuple(graph(job[1], rows) for rows in states)
        if chart:
            require(expected == tuple(layout(job[1], rows) for rows in states), name)
        for method in methods:
            replies = method(job)
            require(type(replies) is tuple and len(replies) == len(expected),
                    (name, method.__name__, "outer shape"))
            for revision, (got, want) in enumerate(zip(replies, expected)):
                require(type(got) is tuple and all(type(v) is int for v in got) and got == want,
                        (name, method.__name__, revision, got, want))
            saved.append((replies, expected))
        return expected

    streams = []
    for seed in (1, 2):
        jobs = app.cases(seed)
        require(type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse"), "cases")
        require(jobs == app.cases(seed), "determinism")
        require(jobs["ordinary"][2] == jobs["adverse"][2], "initial drawing")
        for name, job in jobs.items():
            answers = verify((seed, name), job, True)
            if name == "adverse":
                require(answers[0] == answers[-1], "return to initial scale")
        streams.append(jobs)
    require(all(streams[0][k] != streams[1][k] for k in streams[0]), "seed variation")
    for name, job in edges():
        answers = verify(name, job, name == "touching")
        if name == "touching":
            require(answers == ((0, 0, 4, 4, 8, 8, 13), (0, 0, 4, 4, 9, 9, 14),
                                (0, 0, 8, 8, 9, 9, 14), (0, 0, 8, 8, 16, 16, 19)), name)
    require(all(actual == expected for actual, expected in saved), "retained replies")
    print("PASS seeds 1 and 2, four edge cases, exact types, order and retained replies")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 -B check.py PATH_TO_TRIAL.py")
    main(Path(sys.argv[1]).resolve())
