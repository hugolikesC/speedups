"""Pass the path to the reviewed trial.py as the first argument."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

import workloads


def reference(payload):
    kind, entries, initial, edits = payload
    assert kind == "rail"
    flags = list(initial)

    def visible(i):
        while i:
            (i, control), = entries[i - 1]
            if flags[control] == 0:
                return 0
        return 1

    replies = []
    for i, value, watch in edits:
        old, flags[i] = flags[i], value
        replies.append((old, visible(watch)))
    return tuple(replies), tuple(flags), tuple(map(visible, range(len(entries) + 1)))


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            exact(a, b)
    else:
        assert actual == expected, (actual, expected)


def validate(job):
    kind, entries, initial, edits = job
    assert kind == "rail"
    assert type(job) is type(entries) is type(initial) is type(edits) is tuple
    assert all(type(x) is int and x in (0, 1) for x in initial)
    for i, entry in enumerate(entries, 1):
        assert type(entry) is tuple and len(entry) == 1 and type(entry[0]) is tuple
        (parent, control), = entry
        assert type(parent) is type(control) is int
        assert 0 <= parent < i and 0 <= control < len(initial)
    for edit in edits:
        assert type(edit) is tuple and all(type(x) is int for x in edit)
        c, b, w = edit
        assert 0 <= c < len(initial) and b in (0, 1) and 0 <= w <= len(entries)
    assert len(repr(job)) < 2**20


def main(path):
    spec = spec_from_file_location("outline_trial", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    methods = (workloads.special, trial.direct, trial.strong, trial.optimized)
    saved = []

    def verify(job):
        validate(job)
        expected = reference(job)
        assert len(repr(expected)) < 2**20
        for method in methods:
            result = method(job)
            exact(result, expected)
            saved.append((result, expected))

    labels = workloads.label()
    assert type(labels) is tuple and len(labels) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    previous = None
    for seed in (1, 2):
        jobs = workloads.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == workloads.cases(seed)
        for name, job in jobs.items():
            if previous is not None:
                assert previous[name] != job
            verify(job)
            print(seed, name, len(job[1]) + 1, len(job[2]), len(job[3]))
        previous = jobs

    verify(("rail", (), (1,), ()))
    tree = (((0, 0),), ((1, 1),), ((1, 1),), ((0, 0),))
    for flags in product((0, 1), repeat=2):
        verify(("rail", tree, flags, ()))
        # A hidden folder can change, then reappear with its setting preserved.
        edits = ((0, 0, 2), (1, 1, 2), (0, 1, 3), (0, 1, 0), (1, 0, 1))
        verify(("rail", tree, flags, edits))
    # Exercise paths and edit histories crossing multiple integer limbs.
    depth = 70
    chain = tuple(((i, i),) for i in range(depth))
    edits = tuple((i, b, depth) for i in reversed(range(depth)) for b in (0, 1))
    verify(("rail", chain, (1,) * depth, edits))
    for result, expected in saved:
        exact(result, expected)
    print("ok")


if __name__ == "__main__":
    main(sys.argv[1])
