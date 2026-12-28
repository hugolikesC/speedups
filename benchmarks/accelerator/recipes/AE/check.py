"""Check full schedules, conditional dependencies and byte boundary handling."""

import re

import example
from speedups.accelerator import Accelerator


def check_reply(reply, titles, frames):
    assert type(reply) is tuple and len(reply) == len(frames)
    assert len(repr(reply).encode("ascii")) < 1024**2
    for calls in reply:
        assert type(calls) is tuple and len(calls) == len(titles)
        for title, row in zip(titles, calls):
            assert type(row) is tuple and len(row) == 3
            assert type(row[0]) is str and row[0] == title
            assert row[1] is None or type(row[1]) is int
            assert type(row[2]) is int


def compare(payload, expected=None):
    assert type(payload) is tuple and len(payload) == 2
    titles, frames = payload
    assert type(titles) is tuple and 1 <= len(titles) <= 12
    assert all(type(t) is str for t in titles)
    assert type(frames) is tuple and 8 <= len(frames) <= 32
    assert all(type(f) is bytes and f.endswith(b"\n") for f in frames)
    assert len(repr(payload).encode("ascii")) < 2 * 1024**2
    direct = example.direct(payload)
    check_reply(direct, titles, frames)
    if expected is not None:
        assert direct == expected
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        reply = example.integrated(engine, payload)
        check_reply(reply, titles, frames)
        assert reply == direct


def hand_case():
    sheet = (
        b"Call 36000\n"
        b"01 T 0002 Takes\n01 F 0000 Marks\n01 M 0005 Tape\n"
        b"01 D 0007 Move\n01 D 0004 Turn\n01 P 0011 Props\n"
        b"01 A 0020 Acting\n01 R 0003 Reset\n"
        b"02 T 0001 Takes\n02 F 0001 Full\n02 M 0009 Tape\n"
        b"02 D 0012 Platform\n02 P 0008 Props\n02 A 0030 Acting\n02 R 0004 Reset\n"
    )
    frames = [sheet]
    for before, after in (
        (b"01 P 0011", b"01 P 0015"),   # Hidden until full scenery is chosen.
        (b"01 F 0000", b"01 F 0001"),
        (b"01 P 0015", b"01 P 0004"),   # Deck work now sets the start.
        (b"01 T 0002", b"01 T 0000"),
        (b"02 R 0004", b"02 R 0007"),   # Unused until a second take is added.
        (b"02 T 0001", b"02 T 0002"),
        (b"Call 36000", b"Call 36060"),
        (b"02 M 0009", b"02 M 0012"),
        (b"02 F 0001", b"02 F 0000"),   # Same start with a new dependency.
        (b"02 M 0012", b"02 M 0010"),
    ):
        assert frames[-1].count(before) == 1
        frames.append(frames[-1].replace(before, after))
    expected = tuple((("Square", a, b), ("Market", c, d)) for a, b, c, d in (
        (36005, 36048, 36060, 36090),
        (36005, 36048, 36060, 36090),
        (36015, 36058, 36070, 36100),
        (36011, 36054, 36066, 36096),
        (None, 36000, 36012, 36042),
        (None, 36000, 36012, 36042),
        (None, 36000, 36012, 36079),
        (None, 36060, 36072, 36139),
        (None, 36060, 36072, 36139),
        (None, 36060, 36072, 36139),
        (None, 36060, 36070, 36137),
    ))
    compare((("Square", "Market"), tuple(frames)), expected)

    whole = example._scan(sheet, 14)
    folded = example._scan(b"", 14)
    for cut in range(len(sheet) + 1):
        left = example._scan(sheet[:cut], 14)
        right = example._scan(sheet[cut:], 14)
        assert example._merge(left, right) == whole
        assert folded == left
        folded = example._merge(folded, example._scan(sheet[cut:cut + 1], 14))
    assert folded == whole


def main():
    name = example.label()
    assert type(name) is str and re.fullmatch(r"[a-zA-Z0-9 -]{1,70}", name)
    hand_case()
    previous = None
    for seed in (1, 2):
        streams = example.inputs(seed)
        assert type(streams) is dict and tuple(streams) == ("local", "turnover")
        assert streams == example.inputs(seed)
        assert streams["local"] != streams["turnover"]
        for kind, payload in streams.items():
            if previous is not None:
                assert payload != previous[kind]
            compare(payload)
            size = sum(map(len, payload[1]))
            assert 40 * 1024 <= size <= 300 * 1024
            print(seed, kind, len(payload[1]), "frames,", size, "bytes")
        previous = streams


if __name__ == "__main__":
    main()
