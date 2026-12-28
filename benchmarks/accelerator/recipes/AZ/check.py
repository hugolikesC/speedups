"""Check every frame and exact output type, including the printing cutoffs."""

import re

import example
from speedups.accelerator import Accelerator


def immutable(value):
    if type(value) is tuple:
        for child in value:
            immutable(child)
    else:
        assert value is None or type(value) in (bytes, str, int, bool)


def check_reply(reply, payload):
    lengths, frames = payload
    immutable(reply)
    assert type(reply) is tuple and len(reply) == len(frames)
    assert len(repr(reply).encode("ascii")) < 2**20
    for frame in reply:
        sections, compact, wide = frame
        assert type(sections) is tuple and len(sections) == len(lengths)
        assert type(compact) is type(wide) is int and min(compact, wide) >= 0
        for (rows, free), length in zip(sections, lengths):
            assert type(rows) is tuple and type(free) is int and 0 <= free <= length
            for title, placed, held in rows:
                assert type(title) is bytes
                assert type(placed) is type(held) is int and min(placed, held) >= 0


def check(payload, expected=None):
    immutable(payload)
    before = repr(payload)
    assert len(before.encode("ascii")) < 2**21
    lengths, frames = payload
    assert type(lengths) is type(frames) is tuple and 8 <= len(frames) <= 32
    assert all(type(n) is int and n >= 0 for n in lengths)
    for documents in frames:
        assert type(documents) is tuple and len(documents) == len(lengths)
        assert all(type(document) is bytes for document in documents)

    direct = example.direct(payload)
    check_reply(direct, payload)
    if expected is not None:
        assert direct == expected
    for engine in (
        Accelerator(),
        Accelerator(verify=True),
        Accelerator(strategy="direct"),
        Accelerator(strategy="reuse", capacity=3, verify=True),
    ):
        result = example.integrated(engine, payload)
        check_reply(result, payload)
        assert result == direct
    assert repr(payload) == before


def hand_check():
    # First title fits exactly on a compact card. Second needs a wide card.
    blue, amber = b"BLUE GARDEN WALK", b"AMBER GARDEN WALK"
    other = b"EXHIBIT SOUTH GATE | qty=3 pitch=35cm\n"
    first = (b"Section one\nEXHIBIT BLUE GARDEN WALK | qty=3 pitch=60cm\n"
             b"EXHIBIT AMBER GARDEN WALK | qty=3 pitch=20cm\r\n")
    second = (b"EXHIBIT BLUE GARDEN WALK | qty=1 pitch=60cm\n"
              b"EXHIBIT AMBER GARDEN WALK | qty=8 pitch=20cm")
    short = second.replace(amber, blue)
    empty = b"Section closed\nNo bookings\n"
    frames = ((first, other), (second, other), (short, other), (short, other),
              (empty, other), (empty, b""), (first, other), (second, other))
    south = (((b"SOUTH GATE", 2, 1),), 30)
    a = (((((blue, 3, 0), (amber, 1, 2)), 0), south), 1, 1)
    b = (((((blue, 1, 0), (amber, 7, 1)), 0), south), 1, 2)
    c = (((((blue, 1, 0), (blue, 7, 1)), 0), south), 2, 0)
    d = ((((), 200), south), 1, 0)
    e = ((((), 200), ((), 100)), 0, 0)
    check(((200, 100), frames), (a, b, c, c, d, e, a, b))


def main():
    name = example.label()
    assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,70}", name)
    hand_check()
    previous = None
    for seed in (1, 2):
        cases = example.inputs(seed)
        assert type(cases) is dict and tuple(cases) == ("local", "turnover")
        assert cases == example.inputs(seed)
        assert cases["local"] != cases["turnover"]
        for name, payload in cases.items():
            if previous is not None:
                assert payload[1] != previous[name][1]
            size = sum(len(doc) for frame in payload[1] for doc in frame)
            assert 40 * 1024 <= size <= 300 * 1024
            check(payload)
        previous = cases


if __name__ == "__main__":
    main()
