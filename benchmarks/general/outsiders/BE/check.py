"""Compare complete versions with a supplied trial module."""

import importlib.util
from itertools import combinations_with_replacement, product
import sys

import workloads


def equal(actual, wanted):
    assert type(actual) is type(wanted)
    if type(wanted) is tuple:
        assert len(actual) == len(wanted)
        for x, y in zip(actual, wanted):
            equal(x, y)
    else:
        assert type(actual) is int and actual == wanted


def verify(target, payload):
    expected = target.direct(payload)
    assert len(expected) == 1 + len(payload[3])
    for run in (target.strong, target.optimized, workloads.special):
        try:
            equal(run(payload), expected)
        except AssertionError:
            print("Mismatch", run.__name__, repr(payload))
            raise
    return expected


def validate(payload):
    kind, initial, events, edits = payload
    assert kind == "schedule" and 1 <= len(initial) <= 256
    assert all(type(x) is int and x >= 0 for x in initial)
    assert all(type(x) is tuple for x in (payload, initial, events, edits))
    assert len(repr(payload)) < 2**20
    tape = list(events)
    for op in ((0, 0, ()),) + edits:
        pos, remove, insert = op
        assert type(op) is tuple and type(insert) is tuple
        assert type(pos) is int and type(remove) is int
        assert 0 <= pos <= pos + remove <= len(tape)
        tape[pos:pos + remove] = insert
        previous = (-1, -1)
        for event in tape:
            lane, box = event
            anchor, height = box
            assert type(event) is tuple and type(box) is tuple
            assert all(type(x) is int for x in (lane, anchor, height))
            assert 0 <= lane < len(initial) and anchor >= 0 and height > 0
            assert previous <= (lane, anchor)
            previous = lane, anchor


def edges():
    yield "schedule", (0,), (), ()
    yield ("schedule", (1,) * 256, (),
           ((0, 0, ((0, (0, 4)), (255, (9, 2)), (255, (9, 2)))),
            (1, 1, ()), (2, 0, ()), (0, 2, ()), (0, 0, ((255, (3, 1)),))))
    yield ("schedule", (2, 1), ((1, (3, 1)), (0, (2, 4)), (1, (0, 1))),
           ((1, 1, ()), (0, 2, ((0, (10, 4)),))))
    yield ("stock", (2, 3), ((0, -5), (0, 4), (1, 1), (1, -3)),
           ((1, 2, ((0, -2), (1, -4))), (1, 2, ()), (1, 0, ((1, 8), (0, 5)))))
    yield ("paint", (0, 0xFFFFFF), ((0, (0x102030, 128)), (1, (1, 0))),
           ((0, 1, ((0, (0xFEDCBA, 255)),)), (0, 0, ((1, (0xACE124, 62)),))))
    # All splice locations in three sorted events and all insert orders up to two.
    for slots in combinations_with_replacement(range(3), 3):
        events = tuple((s, (i + 2, i + 3)) for i, s in enumerate(slots))
        for pos in range(4):
            for stop in range(pos, 4):
                for size in range(3):
                    for ids in product(range(3), repeat=size):
                        insert = tuple((s, (1, i + 5)) for i, s in enumerate(ids))
                        yield "schedule", (1, 4, 7), events, ((pos, stop - pos, insert),)


def main(path):
    spec = importlib.util.spec_from_file_location("tested_trial", path)
    target = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(target)
    names = workloads.label()
    assert type(names) is tuple and len(names) == 2
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in names)
    saved = []
    prior = {}
    for seed in (1, 2):
        cases = workloads.cases(seed)
        assert tuple(cases) == ("ordinary", "adverse") and cases == workloads.cases(seed)
        for name, payload in cases.items():
            assert payload != prior.get(name)
            prior[name] = payload
            validate(payload)
            expected = verify(target, payload)
            saved.append((workloads.special(payload), expected))
            print(seed, name, len(payload[1]), "rails,", len(payload[2]), "boxes,",
                  len(payload[3]), "edits,", len(repr(payload)), "input characters")
    count = 0
    for payload in edges():
        verify(target, payload)
        count += 1
    for result, expected in saved:
        equal(result, expected)
    print("OK", count, "additional jobs")


if __name__ == "__main__":
    main(sys.argv[1])
