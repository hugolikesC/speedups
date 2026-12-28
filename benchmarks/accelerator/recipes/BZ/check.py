"""Small direct and integrated checks for the court handover queue."""

import re

import example
from speedups.accelerator import Accelerator


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(actual) is tuple:
        assert len(actual) == len(expected)
        for item, other in zip(actual, expected):
            same(item, other)
    else:
        assert type(actual) in (str, int, bytes, bool, type(None))
        assert actual == expected


def check_answers(payload, expected):
    assert type(expected) is tuple and len(expected) == len(payload)
    assert all(type(frame) is tuple and len(frame) == 3 for frame in expected)
    assert len(repr(expected).encode()) < 1024 * 1024
    for engine in (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        same(example.integrated(engine, payload), expected)


def hand():
    tape = b"12am3bcrft.1c"
    assert example._score(tape) == (7, 9)
    for i in range(len(tape) + 1):
        parts = example._score(tape[:i]), example._score(tape[i:])
        assert example._add(*parts) == (7, 9)

    # Estimated release times are 76, 70, 64, 64 and 76 minutes.
    games = (("A1", 60, b"2b"), ("B1", 60, b"3"), ("A2", 60, b"22"),
             ("B2", 60, b"abc"), ("A3", 60, b"3c"))
    a = ("P", 68, "A1", "A3", 2)
    b = ("Q", 66, "B1", None, 0)
    c = ("R", 64, "A2", "A3", 2)
    d = ("S", 60, "B2", None, 0)
    jobs = (a, b, c, d)
    # With A3 clear at 64, a transfer can avert all eight minutes of delay.
    early = games[:-1] + (("A3", 60, b"3c33"),)
    moved = ("R", 62, "B2", "A3", 6)
    later = ("S", 70, "A2", None, 0)
    changed = (a, b, moved, later)
    payload = ((games, jobs), (early, jobs), (early, changed), (games, changed))
    # Priorities in input order are (24,12,0,12), (8,12,0,12),
    # (8,12,6,-6) and (24,12,6,-6). The earlier job wins each tie.
    expected = ((a, b, d), (b, d, a), (b, a, moved), (a, b, moved))
    same(example.direct(payload), expected)
    check_answers(payload, expected)


def main():
    assert re.fullmatch("[a-zA-Z0-9 -]{1,70}", example.label())
    hand()
    previous = None
    for seed in (1, 2):
        data = example.inputs(seed)
        repeat = example.inputs(seed)
        assert tuple(data) == tuple(repeat) == ("local", "turnover")
        assert data["local"] != data["turnover"]
        for name, payload in data.items():
            same(payload, repeat[name])
            assert 8 <= len(payload) <= 32
            if previous is not None:
                assert payload != previous[name]
            size = len(repr(payload).encode())
            assert size < 2 * 1024 * 1024
            answer = example.direct(payload)
            check_answers(payload, answer)
            same(payload, repeat[name])
            volume = sum(len(tape) for games, _ in payload for _, _, tape in games)
            print(seed, name, len(payload), "frames", volume, "tape bytes",
                  size, "payload bytes", len(repr(answer).encode()), "answer bytes")
        previous = data
    print("All checks passed")


if __name__ == "__main__":
    main()
