"""Small end-to-end checks for the fixture bulletin."""

import example
from speedups.accelerator import Accelerator


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(actual) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            exact(a, b)
    else:
        assert type(actual) in (str, bytes, int, bool, type(None))
        assert actual == expected, (actual, expected)


def compare(frames, hand=None):
    assert type(frames) is tuple and 8 <= len(frames) <= 32
    assert all(type(frame) is bytes for frame in frames)
    before = repr(frames)
    assert len(before.encode()) < 2 * 1024 * 1024
    answer = example.direct(frames)
    assert type(answer) is tuple and len(answer) == len(frames)
    assert len(repr(answer).encode()) < 1024 * 1024
    for row in answer:
        assert type(row) is tuple and len(row) == 2
        assert type(row[0]) is str and type(row[1]) is int
    if hand is not None:
        exact(answer, hand)
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        exact(example.integrated(engine, frames), answer)
    assert repr(frames) == before


def hand_check():
    header = b"J3|W01-Sat|A01|A02|"
    booked = header + b"09:00|Court F|"
    scheduled = booked + b"S|\n"
    scored = booked + b"F|2-2\n"
    draft = b"J4|W01-Sat|A03|A04|||F|\n"
    frames = (b"", scheduled, booked + b"F|\n", scored, scored,
              scored + draft, draft, draft[:-1], draft[:-1] + b"3-0\n",
              header + b"|Court F|S|\n", header + b"10:30||S|\n",
              scheduled[:-1], scheduled, b"")
    expected = (("empty", 0), ("release", 0), ("hold", 1),
                ("release", 0), ("release", 0), ("hold", 3),
                ("hold", 3), ("receiving", 2), ("hold", 2),
                ("hold", 1), ("hold", 1), ("receiving", 0),
                ("release", 0), ("empty", 0))
    compare(frames, expected)


def check():
    title = example.label()
    assert type(title) is str and title.isascii() and 1 <= len(title) <= 70
    assert all(c.isalnum() or c in " -" for c in title)
    hand_check()
    previous = None
    for seed in (1, 2):
        streams = example.inputs(seed)
        assert type(streams) is dict and tuple(streams) == ("local", "turnover")
        assert streams["local"] != streams["turnover"]
        exact(tuple(streams.items()), tuple(example.inputs(seed).items()))
        for name, frames in streams.items():
            if previous is not None:
                assert frames != previous[name]
            assert 40 * 1024 <= sum(map(len, frames)) <= 300 * 1024
            compare(frames)
        previous = streams


if __name__ == "__main__":
    check()
