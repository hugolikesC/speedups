"""Check the bulletin selection, including ties and shifts in text positions."""

import re

import example
from speedups.accelerator import Accelerator


def _shape(value):
    if type(value) is tuple:
        return tuple(map(_shape, value))
    assert type(value) in (int, str, bytes, bool, type(None))
    return type(value)


def _compare(frames, expected):
    shape = _shape(expected)
    assert len(expected) == len(frames)
    assert all(len(row) == 4 for row in expected)
    assert len(repr(expected).encode()) < 1024**2
    for text, row in zip(frames, expected):
        for start, stop, notice in row:
            assert 0 <= start < stop <= len(text) and text[start:stop] == notice
    for engine in (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        actual = example.integrated(engine, frames)
        assert _shape(actual) == shape and actual == expected


def _hand():
    a = "Fixture 1 @ 12:00 Court 1 [NEXT]"
    b = "Fixture 2 @ 10:00 Court 2 [LIVE 2-1]"
    c = "Fixture 3 @ 11:00 Court 5 [MOVED]"
    d = "Fixture 4 @ 10:00 Court 3 [LIVE 0-0]"
    e = "Fixture 5 @ 10:00 Court 1 [LIVE 3-3]"
    f = "Fixture 6 @ 10:00 Court 4 [LIVE 3-0]"
    g = "Fixture 7 @ 09:00 Court 2 [FINAL 1-1]"
    first = "é " + "\n".join((a, b, c, d, e, f, g, "x" + c, c.replace("11", "24")))
    moved = "Fixture 1 @ 12:00 Court 5 [MOVED]"
    second = first.replace(a, moved).replace("2-1", "3-1")
    before = ((72, 105, c), (106, 142, d), (143, 179, e), (35, 71, b))
    after = ((73, 106, c), (2, 35, moved), (107, 143, d), (144, 180, e))
    later = "Fixture 8 @ 09:30 Court 3 [FINAL 5-2]"
    routine = "\n".join((g, later, f, a))
    remaining = ((113, 145, a), (76, 112, f), (38, 75, later), (0, 37, g))
    # All ranking inputs stay identical after the fixture desk reverses the order.
    tied = tuple(f"Fixture {n} @ 11:00 Court {n} [NEXT]" for n in range(1, 6))
    forward = ((0, 32, tied[0]), (33, 65, tied[1]), (66, 98, tied[2]), (99, 131, tied[3]))
    backward = ((0, 32, tied[4]), (33, 65, tied[3]), (66, 98, tied[2]), (99, 131, tied[1]))
    frames = (first, second, routine, first, "\n".join(tied), "\n".join(reversed(tied)))
    expected = (before, after, remaining, before, forward, backward)
    actual = example.direct(frames)
    assert _shape(actual) == _shape(expected) and actual == expected
    _compare(frames, expected)


def main():
    _hand()
    assert re.fullmatch(r"[A-Za-z0-9 -]{1,70}", example.label())
    seen = set()
    for seed in (1, 2):
        generated = example.inputs(seed)
        assert type(generated) is dict and tuple(generated) == ("local", "turnover")
        assert generated == example.inputs(seed)
        for name, frames in generated.items():
            assert type(frames) is tuple and 8 <= len(frames) <= 32
            assert all(type(frame) is str for frame in frames)
            assert frames not in seen
            seen.add(frames)
            distinct = len(set(frames))
            assert distinct > 1 and (distinct < len(frames)) == (name == "local")
            size = len(repr(frames).encode())
            assert 40 * 1024 <= sum(len(frame.encode()) for frame in frames)
            assert size < 250 * 1024
            answer = example.direct(frames)
            _compare(frames, answer)
            print(seed, name, len(frames), distinct, size, len(repr(answer).encode()))
    print("OK")


if __name__ == "__main__":
    main()
