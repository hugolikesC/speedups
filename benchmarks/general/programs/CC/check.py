"""Offline comparisons against fresh scalar projections of every prefix."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from pathlib import Path


def load():
    spec = spec_from_file_location("trial_candidate", Path(__file__).with_name("trial.py"))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def valid(value, depth=0):
    assert depth <= 12
    if type(value) is tuple:
        for part in value:
            valid(part, depth + 1)
    elif type(value) is int:
        assert value.bit_length() <= 256
    elif type(value) is str:
        assert value.isascii()
    else:
        assert type(value) in (bool, bytes, type(None))


def project(kind, spec, flags):
    if kind == "rail":
        seen = {0}
        for stop, incoming in enumerate(spec, 1):
            if any(s in seen and flags[line] for s, line in incoming):
                seen.add(stop)
        return tuple(int(i in seen) for i in range(len(spec) + 1))
    if kind == "kits":
        ready = {i for i, flag in enumerate(flags) if flag}
        for i, (a, b, c, d) in enumerate(spec, len(flags)):
            if {a, b} <= ready or {c, d} <= ready:
                ready.add(i)
        return tuple(int(i in ready) for i in range(len(flags) + len(spec)))
    start, patch = spec
    wires = list(range(len(start)))
    for a, b, control in patch:
        if flags[control]:
            wires[a], wires[b] = wires[b], wires[a]
    return tuple(start[i] for i in wires)


def compare(module, job):
    kind, spec, initial, edits = job
    flags, replies = list(initial), []
    for s, value, watch in edits:
        old, flags[s] = flags[s], value
        replies.append((old, project(kind, spec, flags)[watch]))
    expected = tuple(replies), tuple(flags), project(kind, spec, flags)
    valid(job)
    before = repr(job)
    assert len(before) < 2**20 and len(repr(expected)) < 2**20
    saved = []
    for call in (module.optimized, module.strong, module.direct):
        answer = call(job)
        valid(answer)
        assert answer == expected and repr(answer) == repr(expected)
        assert repr(job) == before
        saved.append(answer)
    return saved, expected


def main():
    trial = load()
    labels = trial.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    saved = []
    earlier = None
    for seed in (1, 2):
        jobs = trial.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("first", "second", "third", "adverse")
        assert jobs == trial.cases(seed)
        for name, job in jobs.items():
            assert earlier is None or job != earlier[name]
            saved.append(compare(trial, job))
        earlier = jobs

    tiny = (
        ("rail", (((0, 0),), (), ((2, 0), (1, 1))), (1, 0), 4),
        ("kits", ((0, 0, 1, 1), (0, 2, 1, 2)), (0, 1), 4),
        ("audio", ((1, 0, 1), ((0, 1, 1), (2, 0, 0), (0, 1, 1))), (1, 1), 3),
        ("rail", (), (0, 0), 1),
        ("kits", (), (0, 0), 2),
        ("audio", ((0, 1), ()), (1, 0), 2),
    )
    count = 0
    for kind, spec, flags, width in tiny:
        for codes in product(range(4), repeat=3):
            edits = tuple((c // 2, c % 2, (j + c) % width) for j, c in enumerate(codes))
            compare(trial, (kind, spec, flags, edits))
            count += 1
        for size in (0, 1, 2, 3, 29, 30, 31, 32, 33, 63, 64, 65, 127, 128, 255, 256):
            edits = tuple((j % 2, (j // 2) % 2, j % width) for j in range(size))
            compare(trial, (kind, spec, flags, edits))
            count += 1
    for answers, expected in saved:
        assert all(answer == expected for answer in answers)
    print("OK", len(saved), "generated jobs and", count, "extra jobs")


if __name__ == "__main__":
    main()
