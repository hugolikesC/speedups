"""Contract checks and independent rehearsal examples."""

import re

import example
from speedups.accelerator import Accelerator


def _check_reply(reply, count):
    assert type(reply) is tuple and len(reply) == count
    assert len(repr(reply).encode("ascii")) < 2**20
    for row in reply:
        assert type(row) is tuple and len(row) == 4
        assert all(type(n) is int and n >= 0 for n in row[:3])
        assert type(row[3]) is bool


def _compare(payload, expected=None):
    assert type(payload) is tuple and len(payload) == 2
    booked, frames = payload
    assert type(booked) is int and booked >= 0
    assert type(frames) is tuple and 8 <= len(frames) <= 32
    assert all(type(tape) is bytes and not tape.translate(None, b"ABCD.") for tape in frames)
    snapshot = repr(payload).encode("ascii")
    assert len(snapshot) < 2**21
    replies = example.direct(payload)
    _check_reply(replies, len(frames))
    if expected is not None:
        assert replies == expected
    for tape, (hold, clear, length, fits) in zip(frames, replies):
        assert length == 5 * len(tape) + hold + clear
        assert fits == (length <= booked)
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        actual = example.integrated(engine, payload)
        _check_reply(actual, len(frames))
        assert actual == replies
    assert repr(payload).encode("ascii") == snapshot
    return replies


def _hand():
    # Changing just the opening preset alters the wait at the unchanged C.
    # A bare stage needs no strike. D alone exactly fills the booking.
    frames = (b"", b"B", b"BC", b"B....C", b"D....C", b"....C",
              b"..B....C..", b"..B....C..", b"B....B......",
              b"." * 17 + b"D...", b"AD", b"D", b"." * 16, b"")
    expected = (
        (0, 0, 0, True),
        (30, 20, 55, True),
        (85, 40, 135, False),
        (65, 40, 135, False),
        (105, 40, 175, False),
        (25, 40, 90, True),
        (55, 30, 135, False),
        (55, 30, 135, False),
        (30, 0, 90, True),
        (0, 35, 140, False),
        (60, 50, 120, False),
        (60, 50, 115, True),
        (0, 0, 80, True),
        (0, 0, 0, True),
    )
    _compare((115, frames), expected)


def _long_runs():
    front, back = b"B" * 1200, b"D" * 1200
    frames = tuple(front + patch + back for patch in (
        b"", b".", b"." * 13, b"." * 14, b"." * 15, b"." * 16,
        b"C", b".C.", b"B", b"", b"D" * 4,
    ))
    replies = _compare((12150, frames))
    assert replies[0] == (100, 50, 12150, True)
    assert replies[3] == (30, 50, 12150, True)
    assert replies[4] == (30, 50, 12155, False)


def main():
    name = example.label()
    assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,70}", name)
    _hand()
    _long_runs()
    first = None
    for seed in (1, 2):
        cases = example.inputs(seed)
        assert type(cases) is dict and tuple(cases) == ("local", "turnover")
        assert all(type(kind) is str for kind in cases)
        assert cases == example.inputs(seed)
        assert cases["local"] != cases["turnover"]
        for kind, payload in cases.items():
            if first is not None:
                assert payload != first[kind]
            frames = payload[1]
            size = sum(map(len, frames))
            assert 40 * 1024 <= size <= 300 * 1024
            assert len(set(frames)) > 1
            replies = _compare(payload)
            print(seed, kind, size, "bytes,", len(set(frames)), "distinct plans,",
                  sum(row[3] for row in replies), "fit out of", len(frames))
        if seed == 1:
            first = cases
    assert example.inputs(1) == first


if __name__ == "__main__":
    main()
