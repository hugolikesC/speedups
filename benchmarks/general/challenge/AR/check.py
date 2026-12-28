"""Compare against the supplied trial.py. Pass its path as the only argument."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from sys import argv

from competitor import _runs, competitor


def load(path):
    spec = spec_from_file_location("reviewed_trial", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    return trial


def equal(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            equal(a, b)
    else:
        assert type(expected) in (int, bytes)
        assert actual == expected


def check(trial, payload, saved, details=False):
    _, snapshots = payload
    expected = trial.direct(payload)
    reply = competitor(payload)
    equal(reply, expected)
    equal(trial.strong(payload), expected)
    equal(trial.optimized(payload), expected)
    saved.append((reply, expected))
    runs = mapped = total = pos = lookups = 0
    for rows, intervals in _runs(snapshots):
        if runs:
            lookups += len(rows)
        runs += 1
        mapped += len(rows)
        for a, b in intervals:
            assert 0 <= a <= b <= len(rows)
            assert rows[a:b] == snapshots[pos].splitlines()
            total += b - a
            pos += 1
    assert pos == len(snapshots)
    if details:
        print("views", pos, "full rows", total, "runs", runs,
              "rows mapped", mapped, "index lookups", lookups)


def extras():
    samples = {
        "orders": (b"007 3 100 1250", b"7\t0  90 10000"),
        "geometry": (b"-3 9 -1", b"-3 -2 6 7 5 0 -11"),
        "search": (b"abc ", b"abc  A\ta z Z"),
    }
    for name, pair in samples.items():
        yield name, ()
        tiny = [b""]
        for n in (1, 2, 3):
            for records in product(pair, repeat=n):
                data = b"\n".join(records)
                tiny.extend((data, data + b"\n"))
        # Every ordered transition, including both choices of final LF.
        yield name, tuple(s for transition in product(tiny, repeat=2) for s in transition)
    huge = str(2**180).encode("ascii")
    row = b"37 2 " + huge + b" 2500"
    yield "orders", (row, row + b"\n", b"", row + b"\n" + row)
    # Same probe but divergent interiors, duplicate starts and false boundaries.
    a = b"x " + b"sky " * 20 + b"sun\n"
    b = b"x " + b"sky " * 20 + b"rain\n"
    c = b"same id changed\n"
    yield "search", (c + a + c, b + c, c + b + c, b + c + a, a + c + a,
                     a + c + a, c + a, b"", a + b, a + b + c)
    yield "search", (b"prefix " + a + c, a + c, a + c + b, c + b + c)
    yield "search", (a[:-1], a[:-1] + b"shine", a + b, b, b"", b"", b)


def main(trial):
    saved = []
    for seed in (1, 2):
        for name, payload in trial.cases(seed).items():
            print(seed, name, end=" ")
            check(trial, payload, saved, True)
            operation, snapshots = payload
            check(trial, (operation, snapshots[::-1]), saved)
    for payload in extras():
        check(trial, payload, saved)
    for actual, expected in saved:
        equal(actual, expected)
    print(len(saved), "jobs checked, including retained replies")


if __name__ == "__main__":
    main(load(argv[1]))
