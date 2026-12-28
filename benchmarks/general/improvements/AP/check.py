"""Compare complete answers and count selected kinds of work. Run without -O."""

from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

from improved import improved


def load(name, source):
    # Only use copies of the two reviewed modules.
    spec = spec_from_file_location(name, source)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def definition(job):
    kind, rules, rows = job
    if kind == "notes":
        return tuple(all(text.find(word) < 0 for word in rules) for text in rows)
    if kind == "clip":
        return tuple(all(a * x + b * y <= c for a, b, c in rules) for x, y in rows)
    if kind == "calendar":
        return tuple(all(not (x & y) for x, y in zip(rules, row)) for row in rows)
    raise ValueError(kind)


def verify(name, job, methods):
    expected = definition(job)
    same = deepcopy(job)
    saved = []
    for func in methods:
        reply = func(job)
        assert type(reply) is tuple and all(type(x) is bool for x in reply), (name, func.__name__)
        assert reply == expected, (name, func.__name__, reply, expected)
        assert same == job, (name, func.__name__, "mutation")
        saved.append(reply)
    assert improved((job[0], job[1], iter(job[2]))) == expected
    assert all(answer == expected for answer in saved)
    return expected


def work(name, job, methods, expected):
    # Transparent wrappers for counting primitive operations in a separate run.
    # Count logical alternatives for tuple endswith, including its first match.
    kind, rules, rows = job
    counters = [0, 0, 0]

    class Request(int):
        def __rand__(self, other):
            counters[0] += 1
            return int(self) & other

    class Abscissa(int):
        def __rmul__(self, other):
            counters[0] += 1
            return int(self) * other

        def __mul__(self, other):
            counters[2] += 1
            return int(self) * int(other)

    class Coefficient(int):
        def __mul__(self, other):
            if other is self:
                counters[1] += 1
                return int(self) * int(other)
            return int(self) * other

    class Report(str):
        def __getitem__(self, index):
            counters[2] += 1
            return super().__getitem__(index)

        def __contains__(self, item):
            counters[0] += 1
            return super().__contains__(item)

        def rfind(self, *args):
            counters[0] += 1
            return super().rfind(*args)

        def endswith(self, words, *args):
            for word in words if isinstance(words, tuple) else (words,):
                counters[1] += 1
                if super().endswith(word, *args):
                    return True
            return False

    if kind == "clip":
        rules = tuple((Coefficient(a), b, c) for a, b, c in rules)
        rows = tuple((Abscissa(x), y) for x, y in rows)
        units = "plane-tests/norms/disk-tests"
    elif kind == "calendar":
        rows = tuple(tuple(map(Request, r)) for r in rows)
        units = "station-intersections"
    else:
        rows = tuple(map(Report, rows))
        units = "substring-searches/anchored-alternatives/slices"
    values = []
    counts = []
    for func in methods:
        counters[:] = 0, 0, 0
        assert func((kind, rules, rows)) == expected
        counts.append(tuple(counters))
        values.append(str(counters[0]) if kind == "calendar" else "%d/%d/%d" % tuple(counters))
    print(name, len(rows), units, *values)
    return counts


def cycle_job(n, events):
    return "calendar", (1,) * n, tuple(tuple(int(k == i) for k in range(n)) for i in events)


def shared_events(n):
    hub = tuple(value for i in range(1, n) for value in (0, i))
    return hub * 3 + (hub[2:] + hub) * 5


def stress():
    cycle = tuple(range(17))
    yield "skips", cycle_job(17, cycle * 3 + (cycle[1:] + cycle) * 5)
    yield "insertions", cycle_job(17, cycle * 3 + ((9,) + cycle * 2) * 5)
    yield "late-cycle", cycle_job(17, (None,) * 90 + cycle * 10)
    yield "overlap", cycle_job(5, (1, 0, 2, 0, 3, 0, 4, 0) * 21)
    for n in (9, 17, 33):
        yield f"shared-{n}", cycle_job(n, shared_events(n))
    # With x=i and y=i*i-1 the excess over bound j*j is 1-(i-j)**2.
    n = 33
    events = shared_events(n)
    planes = tuple((2 * j, -1, j * j) for j in range(n))
    yield "shared-planes", ("clip", planes, tuple((i, i * i - 1) for i in events))
    words = tuple(f"marker {i:04d}" for i in range(n))
    yield "shared-notes", ("notes", words, tuple(words[i] + "." for i in events))
    yield "disrupted", cycle_job(17, cycle * 4 + (0, None, 2, 0, 1, 2) * 9 + cycle[::-1] * 4)
    yield "false-starts", cycle_job(17, (16, 15, 16, 15, None, None, None) * 18)
    yield "cheap-first", cycle_job(32, (0, 0, 0, None, 1, 0, 1, 0, None, 0) * 15)
    yield "dense", ("calendar", (7,) * 20, ((7,) * 20,) * 100)
    yield "drifting-text", ("notes", ("end", "b end", "ending", "bend"),
                            tuple("bend" + "!" * i for i in range(80)))
    yield "same-tail", ("notes", tuple(chr(i) + " tail" for i in range(65, 91)),
                        tuple(chr(65 + (i * i) % 26) + " tail" + "." * (i % 3)
                              for i in range(120)))


def edges():
    for kind, rows in (("notes", ("", "one")), ("calendar", ((), ())),
                       ("clip", ((0, 0), (-1, 0)))):
        yield kind, (), rows
        yield kind, (), ()
    yield "notes", ("", "x"), ("", "x", "4") * 4
    yield "notes", ("a", "a a", "a", " b", "\0", "A"), ("", "A", "  ", "b", "a!", "\0") * 13
    yield "notes", ("a b c", "a b", "b c", " b", "abc"), ("a b c", "", "abc", " a b", "b c") * 21
    yield "notes", ("word",), ()
    yield "notes", ("xyz", "yz", "yy"), ("xyz" + "b" * 99, "", "x", "xyz", "yy", "yz") * 17
    z = 1 << 230
    points = ((0, 0), (z, 0), (z + 1, 0), (-z, 1), (z, z), (z - 1, z + 2)) * 14
    yield "clip", ((1, 0, z), (0, 0, 0), (0, 1, z), (1, 1, 2 * z)), points
    yield "clip", ((0, 0, 1), (0, 0, 0)), points
    yield "clip", ((0, 0, -1),), points
    yield "clip", ((1, 0, -1), (-1, 0, 1)), points
    yield "clip", ((3, 4, 25), (3, 4, 25), (-4, 3, 25)), tuple(product(range(-6, 7), repeat=2))
    yield "clip", ((1, 0, 0),), ()
    yield "calendar", (0, 1, z, z - 1), ((1, 0, z, 1), (1, 1, 0, z), (z, z, z - 1, z)) * 28
    yield "calendar", (0,), ((1,), (z,), (0,)) * 18
    yield "calendar", (1,), ()
    for events in product((None, 0, 1), repeat=6):
        yield cycle_job(2, events)


def main(trial_source, rival_source):
    trial = load("trial", trial_source)
    rival = load("rival", rival_source)
    methods = trial.direct, trial.strong, trial.optimized, rival.competitor, improved
    print("Columns in order", *(f.__name__ for f in methods))
    count = total = 0
    for seed in (1, 2):
        for key, job in trial.cases(seed).items():
            name = f"{seed}-{key}"
            expected = verify(name, job, methods)
            work(name, job, methods, expected)
            count += 1
            total += len(expected)
    for name, job in stress():
        expected = verify(name, job, methods)
        counts = work(name, job, methods, expected)
        if name in ("shared-33", "shared-planes"):
            n = len(job[1])
            assert counts[-1][0] == len(expected) + n * (n - 1) // 2 + 1 + 5 * 7
        count += 1
        total += len(expected)
    for i, job in enumerate(edges()):
        expected = verify(i, job, methods)
        count += 1
        total += len(expected)
    print("Passed", count, "jobs and", total, "row answers per method")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Expected the original module and competing module as arguments")
    main(*sys.argv[1:])
