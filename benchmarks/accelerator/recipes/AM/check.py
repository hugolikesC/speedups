"""Check the timetable example against a pencil trace and full recomputation."""

import re

import example
from speedups.accelerator import Accelerator


def check_tree(value):
    if type(value) is tuple:
        for element in value:
            check_tree(element)
    else:
        assert type(value) in (int, str)


def check_reply(reply, frames, k):
    check_tree(reply)
    assert type(reply) is tuple and len(reply) == len(frames)
    assert len(repr(reply).encode()) < 1024 * 1024
    for board in reply:
        assert type(board) is tuple and len(board) <= k
        for entry in board:
            assert type(entry) is tuple and len(entry) == 6
            name, platform, a, b, lo, hi = entry
            assert type(name) is str and all(type(n) is int for n in entry[1:])
            assert platform > 0 and 0 <= a < b and lo < hi


def compare(payload, expected=None):
    check_tree(payload)
    original = repr(payload)
    assert len(original.encode()) < 2 * 1024 * 1024
    (_, _, k), frames = payload
    direct = example.direct(payload)
    check_reply(direct, frames, k)
    if expected is not None:
        assert direct == expected
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        actual = example.integrated(engine, payload)
        check_reply(actual, frames, k)
        assert actual == direct
    assert repr(payload) == original


def hand_check():
    runs = (
        ((10, 3, 1), (2, 4, 2)),
        ((11, 4, 1), (1, 2, 2)),
        ((11, 2, 2), (2, 5, 2)),
    )
    setup = (("Hill", "Bay"), runs, 2)
    frames = (
        ((), ()),
        (((1, "Old Bay"),), ()),
        ((), ((2, 1, 2, 5, 1),)),
        ((), ((0, 0, 10, 1, 1),)),
        ((), ((0, 0, 12, 2, 1), (1, 0, 12, 2, 1), (2, 0, 11, 2, 1))),
        ((), ((1, 0, 12, 2, 3), (1, 1, 1, 2, 3), (2, 0, 11, 2, 2))),
        ((), ()),
        ((), ((1, 1, 1, 2, 2),)),
        ((), ((0, 1, 3, 4, 2), (1, 1, 2, 2, 2))),
    )
    # The fourth frame makes two visits touch at 11. The last moves
    # a one-minute conflict without changing its priority.
    hill = ("Hill", 1, 0, 1, 11, 13)
    expected = (
        (("Bay", 2, 0, 2, 15, 19), hill),
        (("Old Bay", 2, 0, 2, 15, 19), hill),
        (hill, ("Old Bay", 2, 0, 1, 16, 18)),
        (("Old Bay", 2, 0, 1, 16, 17),),
        (("Hill", 1, 0, 1, 12, 14), ("Hill", 1, 0, 2, 12, 13)),
        (),
        (),
        (("Old Bay", 2, 0, 1, 16, 17),),
        (("Old Bay", 2, 0, 1, 17, 18),),
    )
    compare((setup, frames), expected)
    # Start a second session with a sign and platform change together.
    first = (frames[1][0], frames[2][1])
    compare((setup, (first,) + frames[2:]), (expected[2],) + expected[2:])


def main():
    assert re.fullmatch("[A-Za-z0-9 -]{1,70}", example.label())
    hand_check()
    seen = set()
    for seed in (1, 2):
        streams = example.inputs(seed)
        assert type(streams) is dict and tuple(streams) == ("local", "turnover")
        assert streams == example.inputs(seed)
        for payload in streams.values():
            assert payload not in seen
            seen.add(payload)
            assert 8 <= len(payload[1]) <= 32
            compare(payload)
    print("Passed two hand traces and four generated sessions in all four settings.")


if __name__ == "__main__":
    main()
