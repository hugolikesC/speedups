"""Small exact checks for departure proof selection."""

import re

import example
from speedups.accelerator import Accelerator


def check_reply(reply, frames):
    assert type(reply) is tuple and len(reply) == len(frames)
    assert len(repr(reply).encode()) < 1024 * 1024
    for sheets, picks in zip(frames, reply):
        assert type(picks) is tuple and len(picks) == 3
        for card in picks:
            assert type(card) is tuple and len(card) == 4
            page, span, line, size = card
            assert type(page) is int and 0 <= page < len(sheets)
            assert type(span) is tuple and len(span) == 2
            start, end = span
            assert type(start) is type(end) is int
            assert 0 <= start < end <= len(sheets[page])
            assert type(line) is str and line == sheets[page][start:end]
            assert type(size) is int and size > 0


def compare(frames, expected=None):
    original = repr(frames)
    direct = example.direct(frames)
    check_reply(direct, frames)
    if expected is not None:
        assert direct == expected
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        result = example.integrated(engine, frames)
        check_reply(result, frames)
        assert result == direct
    assert repr(frames) == original


def hand_check():
    # The three display widths are 38, 73 and 62 tenths of an em.
    # They allow 47, 24 and 29 whole points in the card window.
    a = "DEP 08:00  MILL  P1"
    b = "DEP 08:20  WIND MILL  P2A"
    c = "DEP 08:40  WIDE BAY  P4"
    d = "DEP 09:00  WIND MILL  P2A"
    e = "DEP 09:20  WIDE BAY  P4"
    bay = "\n".join(("STATION  BAY", a, b, c))
    oak = "\n".join(("STATION  OAK", d, e))
    edited = bay.replace(b, "DEP 08:20  MILL  P1")
    # A shorter name moves the next span. Reordering the sheets changes ties.
    moved = e + "A"
    frames = ((bay, "", oak), (edited, "", oak), (oak, "", bay),
              (bay, "", oak.replace(e, moved)))
    expected = (
        ((0, (33, 58), b, 24), (2, (13, 38), d, 24), (0, (59, 82), c, 29)),
        ((2, (13, 38), d, 24), (0, (53, 76), c, 29), (2, (39, 62), e, 29)),
        ((0, (13, 38), d, 24), (2, (33, 58), b, 24), (0, (39, 62), e, 29)),
        ((0, (33, 58), b, 24), (2, (13, 38), d, 24), (2, (39, 63), moved, 26)),
    )
    compare(frames, expected)


def main():
    assert re.fullmatch(r"[A-Za-z0-9 -]{1,70}", example.label())
    hand_check()
    previous = None
    for seed in (1, 2):
        inputs = example.inputs(seed)
        assert type(inputs) is dict and tuple(inputs) == ("local", "turnover")
        assert inputs == example.inputs(seed)
        assert inputs["local"] != inputs["turnover"]
        for kind, frames in inputs.items():
            assert previous is None or previous[kind] != frames
            assert type(frames) is tuple and 8 <= len(frames) <= 32
            assert len(repr(frames).encode()) < 250 * 1024
            for sheets in frames:
                assert type(sheets) is tuple
                assert all(type(sheet) is str for sheet in sheets)
            compare(frames)
        previous = inputs


if __name__ == "__main__":
    main()
