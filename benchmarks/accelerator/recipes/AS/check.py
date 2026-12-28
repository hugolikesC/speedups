"""Check the complete queue display, including ordering inside tied bands."""

import re

import example
from speedups.accelerator import Accelerator


def _plain(value):
    if type(value) is tuple:
        for member in value:
            _plain(member)
    else:
        assert type(value) in (str, bytes, int, bool, type(None))


def _same(got, expected):
    assert type(got) is type(expected)
    if type(got) is tuple:
        assert len(got) == len(expected)
        for a, b in zip(got, expected):
            _same(a, b)
    else:
        assert got == expected, (got, expected)


def _compare(frames, expected=None):
    _plain(frames)
    before = repr(frames)
    assert len(before.encode()) < 2 * 1024 * 1024
    direct = example.direct(frames)
    _plain(direct)
    assert type(direct) is tuple and len(direct) == len(frames)
    assert len(repr(direct).encode()) < 1024 * 1024
    if expected is not None:
        _same(direct, expected)
    for settings in ({}, {"verify": True}, {"strategy": "direct"},
                     {"strategy": "reuse", "capacity": 3, "verify": True},
                     {"strategy": "reuse", "verify": True}):
        actual = example.integrated(Accelerator(**settings), frames)
        _same(actual, direct)
    assert repr(frames) == before


def _small():
    # On the first plan the two presses have eight and one signs waiting.
    # On the second they have nine and zero. The third reorders tied work.
    plan = b"AAB.bbbb\nbbbbcF"
    edit = b"BBBBbbbb\nbbbbbF"
    tickets = ((70, 0, 3, 0, 10), (40, 1, 4, 0, 16), (30, 1, 0, 8, 11),
               (10, 2, 0, 9, 15), (20, 5, 1, 2, 9), (50, 3, 2, 1, 13),
               (60, 2, 1, 0, 21))
    first = (2, 1, 0, 0, 0, 1, 4, 4, 0)
    second = (0, 4, 0, 0, 0, 1, 8, 0, 0)
    # Priority bands in ticket order are (1,3,1,2,0,2,-2) and (4,0,2,1,0,2,-2).
    _compare(((plan, tickets), (edit, tickets), (plan, tickets[::-1])),
             ((first, (40, 10, 50, 70, 30)), (second, (70, 30, 50, 10, 40)),
              (first, (40, 50, 10, 30, 70))))
    for data in (plan, edit, b"", b"ABCDEF.012345\nabcdef"):
        for i in range(len(data) + 1):
            combined = example._merge(example._scan(data[:i]), example._scan(data[i:]))
            _same(combined, example._scan(data))


def main():
    assert re.fullmatch(r"[A-Za-z0-9 -]{1,70}", example.label())
    _small()
    seen = set()
    for seed in (1, 2):
        streams = example.inputs(seed)
        assert tuple(streams) == ("local", "turnover")
        _same(tuple(streams.items()), tuple(example.inputs(seed).items()))
        for frames in streams.values():
            assert type(frames) is tuple and 8 <= len(frames) <= 32
            assert frames not in seen
            seen.add(frames)
            assert 40 * 1024 <= sum(len(plan) for plan, _ in frames) <= 300 * 1024
            for plan, tickets in frames:
                assert type(plan) is bytes and type(tickets) is tuple
                assert len(tickets) >= 5 and len({t[0] for t in tickets}) == len(tickets)
                for _, zone, stands, signs, deadline in tickets:
                    assert 0 <= zone < 6 and min(stands, signs, deadline) >= 0
                    assert stands or signs
            _compare(frames)
    print("Hand example, split checks and four streams passed in five configurations.")


if __name__ == "__main__":
    main()
