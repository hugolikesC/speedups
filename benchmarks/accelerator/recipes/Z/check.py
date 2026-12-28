"""Check the full rehearsal board against hand calculations and fresh counts."""

import example
from speedups.accelerator import Accelerator


def _size(value):
    return len(repr(value).encode("utf-8"))


def _immutable(value):
    if type(value) is tuple:
        for part in value:
            _immutable(part)
    else:
        assert type(value) in (str, bytes, int, type(None), bool)


def _check(payload, hand=None):
    _immutable(payload)
    assert _size(payload) < 2 * 1024**2
    expected = example.direct(payload)
    assert type(expected) is tuple and len(expected) == len(payload[1])
    assert _size(expected) < 1024**2
    _immutable(expected)
    if hand is not None:
        assert expected == hand
    for board in expected:
        assert type(board) is tuple and len(board) == 4
        assert len({row[0] for row in board}) == 4
        for row in board:
            assert type(row) is tuple and tuple(map(type, row)) == (bytes, str, str)
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True),
                   Accelerator(strategy="reuse", verify=True)):
        actual = example.integrated(engine, payload)
        _immutable(actual)
        assert actual == expected


def _hand():
    initial = (("stage", ((1080, 1090), (1120, 1140))),
               ("deck", ((1100, 1110),)), ("props", ((1085, 1095),)), ("fly", ()))
    first = b"[BENCH] ARCH#CITY_DROP CAFE_SET;BRIDGE 9BRIDGE ARCH\xffBENCH BENCH_2"
    second = first + b" BRIDGE/BRIDGE"
    frames = ((first, ()),
              (second, (("deck", ()), ("props", ((1080, 1260),)))),
              (second, (("stage", ((1080, 1245),)),)),
              (first, (("props", ()),)))
    # ARCH has two ten-minute gaps before 19:00, too short for its 15 minutes.
    # BRIDGE then leads. In the last two frames only the final 15 minutes fit.
    hand = (
        ((b"BENCH", "props", "18:15-18:25"), (b"ARCH", "deck", "19:00-19:15"),
         (b"CITY_DROP", "fly", "18:10-18:25"), (b"CAFE_SET", "props", "18:15-18:25")),
        ((b"BRIDGE", "deck", "18:10-18:30"), (b"BENCH", "props", "defer"),
         (b"ARCH", "deck", "18:10-18:25"), (b"CITY_DROP", "fly", "18:10-18:25")),
        ((b"BRIDGE", "deck", "defer"), (b"BENCH", "props", "defer"),
         (b"ARCH", "deck", "20:45-21:00"), (b"CITY_DROP", "fly", "20:45-21:00")),
        ((b"BENCH", "props", "20:45-20:55"), (b"ARCH", "deck", "20:45-21:00"),
         (b"CITY_DROP", "fly", "20:45-21:00"), (b"CAFE_SET", "props", "20:45-20:55")),
    )
    _check((initial, frames), hand)


def main():
    title = example.label()
    assert type(title) is str and 1 <= len(title) <= 70 and title.isascii()
    assert all(c.isalnum() or c in " -" for c in title)
    _hand()
    seen = []
    for seed in (1, 2):
        jobs = example.inputs(seed)
        assert type(jobs) is dict and tuple(jobs) == ("local", "turnover")
        assert jobs == example.inputs(seed)
        for payload in jobs.values():
            assert payload not in seen
            seen.append(payload)
            initial, frames = payload
            assert 8 <= len(frames) <= 32
            assert all(type(sheet) is bytes for sheet, _ in frames)
            assert 40 * 1024 <= sum(len(sheet) for sheet, _ in frames) <= 300 * 1024
            names = {key for key, _ in initial}
            assert names == {"stage", "deck", "props", "fly"}
            for batch in [initial] + [changes for _, changes in frames]:
                assert len(batch) == len({key for key, _ in batch})
                for key, intervals in batch:
                    assert key in names and type(intervals) is tuple
                    assert all(type(a) is type(b) is int and 1080 <= a < b <= 1260
                               for a, b in intervals)
            _check(payload)
        assert jobs == example.inputs(seed)


if __name__ == "__main__":
    main()
