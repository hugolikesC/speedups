"""Check the complete packing plan across all public execution modes."""

import re

import example
from speedups.accelerator import Accelerator


def hand_case():
    a = (b"Q00001 | OPEN SHELF x20\nQ00002 | OPEN SHELF x4\n"
         b"Q00003 | OPEN HOLD x5\nQ00004 | OPEN ROOM x8\n"
         b"Q00005 | DONE ROOM x40\n")
    b = a.replace(b"SHELF x4", b"SHELF x5")
    c = b.replace(b"ROOM x8", b"ROOM x9")
    d = c.replace(b"HOLD x5", b"HOLD x8")
    bulk = b"Q00006 | OPEN ROOM x70\n"
    ignored = b"Q00007 | PREOPEN SHELF x44\n"
    frames = ((a, bulk), (b, bulk), (c, bulk), (d, bulk),
              (c, c), (bulk, b""), (ignored, b""), (a, bulk))

    # The first two shelf orders share a sheet. With 25 labels, the first
    # desk fills a 20-sheet pouch. Two more room signs require another pouch.
    small = (1, 18, 1)
    full = (2, 18, 1)
    split = (2, 20, 2)
    seven = (0, 140, 7)
    zero = (0, 0, 0)
    expected = (
        ((small, seven), (1, 158, 1)),
        ((full, seven), (2, 158, 1)),
        ((split, seven), (2, 160, 2)),
        ((split, seven), (2, 160, 2)),
        ((split, split), (4, 40, 1)),
        ((seven, zero), (0, 140, 1)),
        ((zero, zero), (0, 0, 0)),
        ((small, seven), (1, 158, 1)),
    )
    return frames, expected


def check_reply(reply, frames):
    assert type(reply) is tuple and len(reply) == len(frames)
    assert len(repr(reply).encode("ascii")) < 1024**2
    for frame, docs in zip(reply, frames):
        assert type(frame) is tuple and len(frame) == 2
        packs, stock = frame
        assert type(packs) is tuple and len(packs) == len(docs)
        for values in (*packs, stock):
            assert type(values) is tuple and len(values) == 3
            assert all(type(value) is int and value >= 0 for value in values)


def exercise(frames, expected=None):
    assert type(frames) is tuple and 8 <= len(frames) <= 32
    for docs in frames:
        assert type(docs) is tuple and len(docs) == len(frames[0]) > 0
        assert all(type(doc) is bytes for doc in docs)
    before = repr(frames)
    assert len(before.encode("ascii")) < 2 * 1024**2
    direct = example.direct(frames)
    check_reply(direct, frames)
    if expected is not None:
        assert direct == expected
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        answer = example.integrated(engine, frames)
        check_reply(answer, frames)
        assert answer == direct
    assert repr(frames) == before
    return direct


def main():
    title = example.label()
    assert type(title) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,70}", title)
    exercise(*hand_case())
    previous = {}
    for seed in (1, 2):
        cases = example.inputs(seed)
        assert type(cases) is dict and tuple(cases) == ("local", "turnover")
        assert cases == example.inputs(seed)
        assert cases["local"] != cases["turnover"]
        for name, frames in cases.items():
            if seed == 2:
                assert previous[name] != frames
            previous[name] = frames
            size = sum(len(doc) for docs in frames for doc in docs)
            assert 40 * 1024 <= size <= 300 * 1024
            assert len(repr(frames).encode("ascii")) < 250 * 1024
            reply = exercise(frames)
            assert len(set(reply)) > 1
            for first, second in zip(frames, frames[1:]):
                different = sum(a != b for a, b in zip(first, second))
                assert different == (1 if name == "local" else len(first))


if __name__ == "__main__":
    main()
