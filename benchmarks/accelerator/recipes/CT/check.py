"""Verify complete work boards, including tied jobs and updated display fields."""

from math import ceil
import re

import example
from speedups.accelerator import Accelerator


def size(tree):
    def visit(value):
        if type(value) is tuple:
            for item in value:
                visit(item)
        else:
            assert type(value) in (str, bytes, int, bool, type(None))

    visit(tree)
    return len(repr(tree).encode())


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            same(a, b)
    else:
        assert actual == expected, (actual, expected)


def check_paths(payload, expected):
    before = repr(payload)
    assert size(expected) < 1024 * 1024
    same(example.direct(payload), expected)
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        same(example.integrated(engine, payload), expected)
    assert repr(payload) == before


def hand_case():
    initial = (
        (101, "Bay A", "labels", 600, 12, False),
        (102, "Bay B", "labels", 600, 12, False),
        (103, "Desk C", "holds", 602, 5, False),
        (104, "Room D", "room", 610, 12, True),
    )
    frames = (
        (),
        ((1, (105, "Bay E", "labels", 600, 12, False)),),
        ((3, (104, "Room D", "room", 605, 12, True)),),
        ((2, (103, "Desk C", "holds", 596, 5, True)),
         (0, (101, "Bay A", "labels", 600, 24, True))),
        (),
        ((2, initial[2]), (0, initial[0]), (3, initial[3])),
        ((1, initial[1]),),
        (),
    )
    a = (0, 101, "Bay A", "labels", 592)
    b = (1, 102, "Bay B", "labels", 592)
    c = (2, 103, "Desk C", "holds", 592)
    d = (3, 104, "Room D", "room", 589)
    e = (1, 105, "Bay E", "labels", 592)
    f = (2, 103, "Desk C", "holds", 581)
    g = (0, 101, "Bay A", "labels", 583)
    expected = ((a, b, c), (a, e, c), (d, a, e), (f, g, d),
                (f, g, d), (a, e, c), (a, b, c), (a, b, c))
    check_paths(((initial, 3), frames), expected)


def rebuild(payload):
    # Recalculate every latest start and sort ascending (start, position).
    (initial, k), frames = payload
    assert 0 < k <= len(initial) and 8 <= len(frames) <= 32
    board = list(initial)
    answers = []
    for batch in frames:
        assert len({i for i, _ in batch}) == len(batch)
        for i, ticket in batch:
            assert type(i) is int and 0 <= i < len(board)
            board[i] = ticket
        rows = []
        for i, (number, where, kind, due, n, extra) in enumerate(board):
            assert type(n) is int and n > 0 and type(extra) is bool
            if kind == "room":
                start = due - (12 if extra else 5) - 2 * ceil(n / 6)
            elif kind == "holds":
                start = due - (7 if extra else 2) - n - 3 * ceil(n / 8)
            else:
                assert kind == "labels"
                start = due - (7 if extra else 3) - 2 * ceil(n / 12) - ceil(n / 4)
            rows.append((start, i, number, where, kind))
        answers.append(tuple((i, num, loc, kind, start)
                             for start, i, num, loc, kind in sorted(rows)[:k]))
    return tuple(answers)


def main():
    title = example.label()
    assert type(title) is str and re.fullmatch("[a-zA-Z0-9 -]{1,70}", title)
    hand_case()
    seen = set()
    for seed in (1, 2):
        data, repeat = example.inputs(seed), example.inputs(seed)
        assert type(data) is type(repeat) is dict
        assert tuple(data) == tuple(repeat) == ("local", "turnover")
        for name, payload in data.items():
            same(payload, repeat[name])
            assert payload not in seen
            seen.add(payload)
            length = size(payload)
            assert length < 2 * 1024 * 1024
            (initial, _), frames = payload
            count = len(initial) + sum(map(len, frames))
            assert 500 <= count <= 5000
            expected = rebuild(payload)
            check_paths(payload, expected)
            print(seed, name, len(frames), "frames", count, "tickets",
                  length, "input bytes", size(expected), "reply bytes")
    print("Hand case and all generated boards passed in all four modes.")


if __name__ == "__main__":
    main()
