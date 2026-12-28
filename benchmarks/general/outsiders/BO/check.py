"""Pass the path to the BO trial module as the first argument."""

import importlib.util
import sys
from itertools import product

from workloads import cases, label, special


def opening(slots, separation):
    assert type(slots) is tuple
    assert all(type(x) is int and 0 <= x < 144 for x in slots)
    assert all(a < b for a, b in zip(slots, slots[1:]))
    for i, (a, b) in enumerate(zip(slots, slots[1:])):
        if b - a - 1 >= separation - 1:
            return i
    return -1


def oracle(job):
    assert type(job) is tuple and len(job) == 4
    kind, separation, slots, edits = job
    assert kind == "jump" and type(separation) is int
    assert type(edits) is tuple
    out = [opening(slots, separation)]
    for edit in edits:
        assert type(edit) is tuple and len(edit) == 3
        lo, hi, block = edit
        assert type(lo) is type(hi) is int and 0 <= lo <= hi <= len(slots)
        assert type(block) is tuple
        slots = slots[:lo] + block + slots[hi:]
        out.append(opening(slots, separation))
    return tuple(out)


def compare(trial, job):
    expected = oracle(job)
    for method in (special, trial.direct, trial.strong, trial.optimized):
        got = method(job)
        if type(got) is not tuple or not all(type(i) is int for i in got) or got != expected:
            raise AssertionError((method.__name__, job, expected, got))
    return expected


def edges(trial):
    assert compare(trial, ("jump", 5, (), ())) == (-1,)
    job = ("jump", 5, (0, 4, 9, 143),
           ((1, 2, ()), (1, 1, (4,)), (0, 4, (143,)), (0, 1, ()),
            (0, 0, (0, 5)), (0, 0, ()), (1, 2, (4,))))
    assert compare(trial, job) == (1, 0, 1, -1, -1, 0, 0, -1)
    for sep in (1, 2, 5, 143, 144):
        compare(trial, ("jump", sep, (0, 143), ((1, 1, (1, 2)), (1, 3, ()))))
    # Every pair of subsets of a small grid, spliced at the differing region.
    grid = (0, 1, 5, 6, 12)
    choices = [tuple(x for x, keep in zip(grid, mask) if keep)
               for mask in product((False, True), repeat=len(grid))]
    for before, after in product(choices, repeat=2):
        lo = 0
        while lo < min(len(before), len(after)) and before[lo] == after[lo]:
            lo += 1
        hi, end = len(before), len(after)
        while hi > lo and end > lo and before[hi - 1] == after[end - 1]:
            hi -= 1
            end -= 1
        compare(trial, ("jump", 5, before,
                        ((lo, hi, after[lo:end]), (lo, end, before[lo:hi]))))


def main(path):
    spec = importlib.util.spec_from_file_location("subject", path)
    trial = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(trial)
    labels = label()
    assert type(labels) is tuple and len(labels) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    first = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, job in jobs.items():
            assert len(repr(job)) < 1 << 20
            if first is not None:
                assert first[name] != job
            answers = compare(trial, job)
            print(seed, name, len(job[2]), "initial bookings,", len(answers),
                  "replies,", answers.count(-1), "absent,", len(repr(job)), "characters")
        first = jobs
    edges(trial)
    print("All four implementations match independent replay.")


if __name__ == "__main__":
    main(sys.argv[1])
