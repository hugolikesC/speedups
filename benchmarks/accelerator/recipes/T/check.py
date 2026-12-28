"""Check register seams and complete pick lists."""

import re

import example
from speedups.accelerator import Accelerator


def check_rows(result, frames):
    assert type(result) is tuple and len(result) == len(frames)
    assert len(repr(result).encode("ascii")) < 1024**2
    for row, (_, cards) in zip(result, frames):
        assert type(row) is tuple and len(row) == len(cards)
        assert all(type(item) is bytes for item in row)


def check_frames(frames, expected=None):
    assert type(frames) is tuple and 8 <= len(frames) <= 32
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        data, cards = frame
        assert type(data) is bytes and type(cards) is tuple
        assert all(type(i) is int and 0 <= i < 200 for i in cards)
    assert len(repr(frames).encode("ascii")) < 2 * 1024**2
    fresh = example.direct(frames)
    check_rows(fresh, frames)
    if expected is not None:
        assert fresh == expected
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        result = example.integrated(engine, frames)
        check_rows(result, frames)
        assert result == fresh
    return fresh


def splits(data):
    scan, merge = example._scan, example._merge
    entire = scan(data)
    for i in range(len(data) + 1):
        assert merge(scan(data[:i]), scan(data[i:])) == entire


def hand_check():
    base = (b"bin 0 A01 3\nbin 1 C01 5\nrequest 4 0 4 0\nrequest 1 0 4 -1\n"
            b"request 5 0 2 0\nbooking 0 5")
    cards = (4, 1, 5, 4, 7)
    wait = b"wait for press-Mon"
    book = b"book press-Mon"
    short = b"restock plywood"
    small = b"pick 2 plywood from A01"
    large = b"pick 4 plywood from A01"
    closed = b"closed"
    frames = [(base, cards)]
    data = base
    for change in (b"bin 0 A01 4", b"bin 1 D01 0", b"booking 0 4",
                   b"bin 0 A01 1", b"booking 0 -", b"bin 1 D01 4",
                   b"request 4 1 6 -1\nbin 2 B02 6\nrequest 1 -"):
        data += b"\n" + change
        frames.append((data + b"\n", cards))
    # An empty request still replaces the register. A missing booking
    # must be free in the next frame, even if the old one was assigned.
    frames.extend(((base, ()), (b"bin 0 A01 5\nrequest 5 0 2 0", (5, 1)),
                   (b"", (5, 5))))
    expected = (
        (wait, b"pick 4 plywood from C01", small, wait, closed),
        (wait, large, small, wait, closed),
        (wait, large, small, wait, closed),
        (large, large, wait, large, closed),
        (short, short, short, short, closed),
        (short, short, short, short, closed),
        (book, b"pick 4 plywood from D01", book, book, closed),
        (b"pick 6 cork from B02", closed, book, b"pick 6 cork from B02", closed),
        (), (book, closed), (closed, closed),
    )
    check_frames(tuple(frames), expected)
    for sample in (b"", b"bin 1 C01 5", base, data + b"\n"):
        splits(sample)

    # Cuts through two adjacent records, including empty middle chunks.
    scan, merge = example._scan, example._merge
    pair = b"bin 0 A01 1\nbin 1 C01 3\nrequest 4 0 2 0"
    expected_summary = scan(pair)
    for i in range(len(pair) + 1):
        for j in range(i, len(pair) + 1):
            a, b, c = scan(pair[:i]), scan(pair[i:j]), scan(pair[j:])
            assert merge(merge(a, b), c) == merge(a, merge(b, c)) == expected_summary


def main():
    name = example.label()
    assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,70}", name)
    hand_check()
    previous = None
    for seed in (1, 2):
        cases = example.inputs(seed)
        assert type(cases) is dict and tuple(cases) == ("local", "turnover")
        assert all(type(key) is str for key in cases)
        assert cases == example.inputs(seed)
        assert cases["local"] != cases["turnover"]
        for mode, frames in cases.items():
            if previous is not None:
                assert frames != previous[mode]
            result = check_frames(frames)
            assert 40 * 1024 <= sum(len(doc) for doc, _ in frames) <= 300 * 1024
            assert len(repr(frames).encode("ascii")) < 250 * 1024
            assert any(row != result[0] for row in result[1:])
        assert cases == example.inputs(seed)
        previous = cases


if __name__ == "__main__":
    main()
