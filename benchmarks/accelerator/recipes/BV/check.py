"""Check the render queue without relying on implementation details."""

import re

import example
from speedups.accelerator import Accelerator


def hand():
    plate = b"RENDER B001 frames=5 slots=2 spf=8;\n"
    faster_plate = b"RENDER B001 frames=4 slots=4 spf=8;\n"
    a = b"RENDER S001 frames=9 slots=4 spf=6 plate=B001 due=120;\n"
    trim = a.replace(b"frames=9", b"frames=10")
    longer = a.replace(b"frames=9", b"frames=13")
    urgent = longer.replace(b"due=120", b"due=24")
    b = b"RENDER S002 frames=6 slots=2 spf=4 plate=B001 due=110;\n"
    tied = b.replace(b"110", b"108")
    skipped = b"PRERENDER S099 frames=1 slots=1 spf=1 plate=B001 due=1;\n"
    payload = ((plate, a + b, skipped), (plate, trim + b), (b, plate + longer),
               (tied, plate, longer), (plate + longer + tied,), (urgent, tied, plate),
               (urgent + tied, faster_plate), (faster_plate, a, b))
    first = ((50, b"B001", 36), (86, b"S002", 24), (90, b"S001", 30))
    tie = ((48, b"B001", 36), (84, b"S001", 36), (84, b"S002", 24))
    expected = (first, first,
                ((48, b"B001", 36), (84, b"S001", 36), (86, b"S002", 24)),
                tie, tie,
                ((-48, b"B001", 36), (-12, b"S001", 36), (84, b"S002", 24)),
                ((-32, b"B001", 20), (-12, b"S001", 36), (84, b"S002", 24)),
                ((66, b"B001", 20), (86, b"S002", 24), (90, b"S001", 30)))
    return payload, expected


def exact(answer, expected):
    assert type(answer) is tuple and len(answer) == len(expected)
    assert len(repr(answer).encode("ascii")) < 2**20
    for frame in answer:
        assert type(frame) is tuple
        for row in frame:
            assert type(row) is tuple and len(row) == 3
            start, job, duration = row
            assert type(start) is int and type(job) is bytes and type(duration) is int
            assert duration > 0
    assert answer == expected


def compare(payload, expected, retained):
    before = repr(payload)
    assert len(before.encode("ascii")) < 2**21
    assert type(payload) is tuple and 8 <= len(payload) <= 32
    assert all(type(frame) is tuple and all(type(d) is bytes for d in frame)
               for frame in payload)
    exact(example.direct(payload), expected)
    for engine in (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        result = example.integrated(engine, payload)
        exact(result, expected)
        retained.append((result, expected))
    assert repr(payload) == before


def main():
    label = example.label()
    assert type(label) is str and re.fullmatch("[a-zA-Z0-9 -]{1,70}", label)
    retained = []
    demo, known = hand()
    compare(demo, known, retained)
    # A shared deadline reduction must also work for a single dependent.
    solo = ((demo[0][0], demo[-1][1]),) * 8
    compare(solo, (((54, b"B001", 36), (90, b"S001", 30)),) * 8, retained)
    previous = None
    for seed in (1, 2):
        cases = example.inputs(seed)
        assert type(cases) is dict and tuple(cases) == ("local", "turnover")
        assert cases == example.inputs(seed) and cases["local"] != cases["turnover"]
        for kind, payload in cases.items():
            if previous is not None:
                assert previous[kind] != payload
            documents = [d for frame in payload for d in frame]
            total = sum(map(len, documents))
            assert 40 * 1024 <= total <= 300 * 1024
            expected = example.direct(payload)
            assert all(len(frame) == 56 for frame in expected)
            assert all(len({job for _, job, _ in frame}) == 56 for frame in expected)
            compare(payload, expected, retained)
            print(seed, kind, "bytes", total, "documents", len(documents),
                  "unique", len(set(documents)), "distinct queues", len(set(expected)))
        previous = cases
    for result, expected in retained:
        exact(result, expected)
    print("PASS", len(retained), "complete integrated replies and retained rechecks")


if __name__ == "__main__":
    main()
