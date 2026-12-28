"""Compare complete rehearsal schedules for all supported search modes."""

import re

from speedups.accelerator import Accelerator

import example


def _payload(frames):
    assert type(frames) is tuple and 8 <= len(frames) <= 32
    assert len(repr(frames).encode("ascii")) < 2 * 1024 * 1024
    width = len(frames[0])
    assert width > 0
    for cards in frames:
        assert type(cards) is tuple and len(cards) == width
        for card in cards:
            assert type(card) is bytes
            assert sum(line.startswith(b"RUN ") for line in card.splitlines()) == 1


def _reply(result, payload):
    assert type(result) is tuple and len(result) == len(payload)
    assert len(repr(result).encode("ascii")) < 1024 * 1024
    for times, cards in zip(result, payload):
        assert type(times) is tuple and len(times) == 3 * len(cards)
        assert all(type(t) is int for t in times)
        previous = 0
        for ready, start, wrap in zip(times[::3], times[1::3], times[2::3]):
            assert previous <= ready <= start < wrap
            assert start % 5 == 0
            previous = wrap


def _compare(payload, expected=None):
    _payload(payload)
    direct = example.direct(payload)
    _reply(direct, payload)
    if expected is not None:
        assert direct == expected
    for engine in (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        result = example.integrated(engine, payload)
        _reply(result, payload)
        assert result == direct


def _hand():
    a = b"SCENE A\nRUN earliest=3 takes=2 minutes=6 deck=4 light=1\n"
    b = b"SCENE B\r\nRUN earliest=25 takes=1 minutes=7 deck=2 light=5\r\n"
    c = b"RUN earliest=50 takes=1 minutes=8 deck=3 light=2"
    dim = a.replace(b"light=1", b"light=3")
    extra = dim.replace(b"takes=2", b"takes=3")
    longer = b"RUN earliest=25 takes=1 minutes=9 deck=2 light=7\n"
    later = longer.replace(b"earliest=25", b"earliest=45")
    short_a = b"RUN earliest=0 takes=1 minutes=4 deck=0 light=0\n"
    short_b = b"RUN  earliest=15 takes=2 minutes=6 deck=0 light=0\n"
    frames = (
        (a, b, c), (dim, b, c), (extra, b, c), (extra, longer, c),
        (extra, later, c), (a, b, c), (a, b, b"NOTES new entry\n" + c),
        (short_a, short_b, c),
    )
    first = (4, 5, 18, 23, 25, 32, 35, 50, 58)
    expected = (
        first, first,
        (4, 5, 25, 30, 30, 37, 40, 50, 58),
        (4, 5, 25, 32, 35, 44, 47, 50, 58),
        (4, 5, 25, 32, 45, 54, 57, 60, 68),
        first, first,
        (0, 0, 4, 4, 15, 28, 31, 50, 58),
    )
    _compare(frames, expected)


def main():
    label = example.label()
    assert type(label) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,70}", label)
    _hand()
    previous = None
    for seed in (1, 2):
        cases = example.inputs(seed)
        assert type(cases) is dict and tuple(cases) == ("local", "turnover")
        assert cases == example.inputs(seed)
        assert cases["local"] != cases["turnover"]
        for name, frames in cases.items():
            assert previous is None or frames != previous[name]
            size = sum(len(card) for cards in frames for card in cards)
            assert 40 * 1024 <= size <= 300 * 1024
            assert len(repr(frames)) < 250 * 1024
            _compare(frames)
        assert example.inputs(seed) == cases
        previous = cases


if __name__ == "__main__":
    main()
