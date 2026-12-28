"""Check library dispatch reports, chunk composition and public execution modes."""

import re

import example
from speedups.accelerator import Accelerator


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for item, wanted in zip(actual, expected):
            exact(item, wanted)
    else:
        assert type(expected) in (int, str, bytes, bool, type(None))
        assert actual == expected


def reference(payload):
    out = []
    names = ("shelf labels", "holds", "room bookings")
    for document, roster in payload:
        ranked = []
        for i, (before, total) in enumerate(roster):
            due = []
            for tickets in (document.count(97 + i), document.count(65 + i)):
                if i % 3 == 0:
                    minutes = tickets + 3 * len(range(0, tickets, 12))
                elif i % 3 == 1:
                    minutes = 2 * tickets + 4 * len(range(0, tickets, 6))
                else:
                    minutes = 10 * tickets
                due.append(minutes)
            shortage = max(due[0] - before, sum(due) - total)
            if shortage > 0:
                ranked.append((-len(range(0, shortage, 15)), i))
        ranked.sort()
        out.append(tuple((i // 3 + 1, names[i % 3], -neg) for neg, i in ranked[:4]))
    return tuple(out)


def compare(payload, expected):
    assert len(repr(expected).encode("ascii")) < 1024 * 1024
    direct = example.direct(payload)
    exact(direct, expected)
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        actual = example.integrated(engine, payload)
        exact(actual, expected)
    return direct


def hand_check():
    none = ((0, 0),) * 24
    later = ((0, 60),) * 24
    log = b"a" * 13 + b"B" * 7 + b"cccDEFFFF"
    frames = (
        (log, none), (log, later), (log.replace(b"B", b"b"), later),
        (b"aA", ((4, 6),) * 24), (b"cC", ((0, 10),) * 24),
        (b"", none), (b"abcdef", none),
        (b".", ((20, 50),) * 24), (b"xxxx", ((20, 50),) * 24),
    )
    labels, holds, rooms = "shelf labels", "holds", "room bookings"
    expected = (
        ((2, rooms, 3), (1, labels, 2), (1, holds, 2), (1, rooms, 2)),
        ((1, labels, 2), (1, rooms, 2)),
        ((1, labels, 2), (1, holds, 2), (1, rooms, 2)),
        ((1, labels, 1),), ((1, rooms, 1),), (),
        ((1, labels, 1), (1, holds, 1), (1, rooms, 1), (2, labels, 1)),
        (), ((8, rooms, 2),),
    )
    exact(reference(frames), expected)
    compare(frames, expected)
    document = b"ABCDEFGHIJKLMNOPQRSTUVWX.abcdefghijklmnopqrstuvwx" + log
    summary = example._scan(document)
    for cut in range(len(document) + 1):
        parts = example._scan(document[:cut]), example._scan(document[cut:])
        exact(example._merge(*parts), summary)


def validate(payload):
    assert type(payload) is tuple and 8 <= len(payload) <= 32
    size = len(repr(payload).encode("ascii"))
    assert size < 2 * 1024 * 1024
    for frame in payload:
        assert type(frame) is tuple and len(frame) == 2
        document, roster = frame
        assert type(document) is bytes and re.fullmatch(rb"[.A-Xa-x]*", document)
        assert type(roster) is tuple and len(roster) == 24
        for pair in roster:
            assert type(pair) is tuple and len(pair) == 2
            assert all(type(n) is int for n in pair) and 0 <= pair[0] <= pair[1]
    volume = sum(len(document) for document, _ in payload)
    assert 40 * 1024 <= volume <= 300 * 1024
    return size, volume


def main():
    name = example.label()
    assert type(name) is str and re.fullmatch(r"[a-zA-Z0-9 -]{1,70}", name)
    hand_check()
    previous = {}
    for seed in (1, 2):
        jobs = example.inputs(seed)
        assert type(jobs) is dict and tuple(jobs) == ("local", "turnover")
        assert jobs == example.inputs(seed)
        for mode, payload in jobs.items():
            assert previous.get(mode) != payload
            previous[mode] = payload
            size, volume = validate(payload)
            reply = compare(payload, reference(payload))
            changed = sum(a != b for a, b in zip(reply, reply[1:]))
            print(seed, mode, "input repr", size, "ledger bytes", volume,
                  "result repr", len(repr(reply)), "changed reports", changed)
        assert jobs == example.inputs(seed)
    print("PASS hand-calculated dispatch, all split points, full-scan oracle,"
          " exact types and four accelerator configurations")


if __name__ == "__main__":
    main()
