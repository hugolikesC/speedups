"""Small exact checks for the workshop example."""

import example
from speedups.accelerator import Accelerator


def immutable(value):
    if type(value) is tuple:
        return all(immutable(item) for item in value)
    return value is None or type(value) in (int, str, bytes, bool)


def validate_answer(result, payload):
    setup, frames = payload
    assert type(result) is tuple and len(result) == len(frames)
    assert len(repr(result).encode()) < 1024 * 1024
    for cards, (_, _, board) in zip(result, frames):
        assert type(cards) is tuple and len(cards) == setup[-1]
        for card in cards:
            assert type(card) is tuple and len(card) == 7
            ticket, source, qty, tool, latest, last, level = card
            assert all(type(i) is int for i in (ticket, qty, tool, latest, level))
            assert source is None or type(source) is int
            assert last is None or type(last) is int
            assert ticket in board and 0 <= level <= 3


def check(payload, hand=None):
    assert immutable(payload)
    original = repr(payload)
    assert len(original.encode()) < 250 * 1024
    expected = example.direct(payload)
    validate_answer(expected, payload)
    if hand is not None:
        assert expected == hand
    for engine in (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        actual = example.integrated(engine, payload)
        validate_answer(actual, payload)
        assert actual == expected
        assert repr(payload) == original


def small():
    bins = ((5, 0, 5, 1), (15, 0, 8, 0), (0, 5, 1, 0), (0, 20, 3, 0))
    kits = ((0, 1, 4), (0, 1, 8), (2, 3, 4))
    tools = ((10, 0), (30, 0), (0, 10))
    bookings = ((0, 0, 12), (1, 1, 23), (2, 2, 22), (0, 1, 42))
    setup = bins, kits, tools, bookings, (10, 20, 30, 40), 3
    # A hold moves ticket zero to the reserve without changing its deadline.
    # The next count then invalidates the reserve and forces a desk issue.
    frames = (
        ((), (), (3, 1, 0, 2)),
        (((0, 5, 2), (3, 4, 0)), ((1, 13),), (3, 1, 0, 2)),
        (((1, 3, 0),), (), (2, 0, 1, 3)),
        (((0, 9, 1),), (), (1, 0, 3, 2)),
        (((0, 0, 0), (1, 0, 0), (3, 0, 0)), ((3, 10),), (3, 2, 1, 0)),
    )
    hand = (
        ((2, None, 4, 2, 5, None, 3), (0, 0, 4, 0, 10, 10, 2), (1, 1, 8, 1, 20, 20, 1)),
        ((1, 1, 8, 1, 10, 10, 2), (0, 1, 4, 0, 10, 10, 2), (2, 3, 4, 2, 20, 20, 1)),
        ((0, None, 4, 0, -5, None, 3), (1, None, 8, 1, -5, None, 3), (2, 3, 4, 2, 20, 20, 1)),
        ((1, 0, 8, 1, 10, 10, 2), (0, 0, 4, 0, 10, 10, 2), (2, 3, 4, 2, 20, 20, 1)),
        ((3, None, 4, 1, -7, None, 3), (2, None, 4, 2, 5, None, 3), (1, None, 8, 1, -5, None, 3)),
    )
    check((setup, frames), hand)


def rounding():
    # Five pieces need two packing minutes. Moving pickup one metre farther
    # makes the round trip exceed 30 metres, losing the run at minute 30.
    bins = ((15, 0, 8, 0), (16, 0, 9, 0))
    setup = bins, ((0, 1, 5),), ((0, 0),), ((0, 0, 33), (0, 0, 103)), (0, 10, 20, 30, 70, 100), 2
    frames = (((), (), (1, 0)), (((0, 8, 4),), (), (1, 0)))
    hand = (
        ((1, 0, 5, 0, 100, 100, 0), (0, 0, 5, 0, 30, 30, 0)),
        ((0, 1, 5, 0, 29, 20, 1), (1, 1, 5, 0, 99, 70, 0)),
    )
    check((setup, frames), hand)


def main():
    label = example.label()
    assert type(label) is str and label.isascii() and 1 <= len(label) <= 70
    assert all(c.isalnum() or c in " -" for c in label)
    small()
    rounding()
    seen = set()
    for seed in (1, 2):
        cases = example.inputs(seed)
        assert type(cases) is dict and tuple(cases) == ("local", "turnover")
        assert repr(cases) == repr(example.inputs(seed))
        for payload in cases.values():
            assert payload not in seen
            seen.add(payload)
            setup, frames = payload
            assert 8 <= len(frames) <= 32
            assert all(len(board) >= setup[-1] for _, _, board in frames)
            assert 500 <= sum(len(board) for _, _, board in frames) <= 5000
            check(payload)


if __name__ == "__main__":
    main()
