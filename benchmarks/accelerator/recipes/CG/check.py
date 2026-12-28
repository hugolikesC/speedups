"""Small checks for the league projections and all accelerator modes."""

import example
from speedups.accelerator import Accelerator


def compare(payload, expected):
    assert type(expected) is tuple and len(expected) == len(payload)
    assert len(repr(expected).encode()) < 1024 * 1024
    for frame, notices in zip(payload, expected):
        assert type(notices) is tuple and len(notices) == 2 * len(frame)
        assert all(type(notice) is bytes for notice in notices)
    for engine in (Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True), Accelerator()):
        result = example.integrated(engine, payload)
        assert type(result) is tuple and result == expected
        assert all(type(frame) is tuple and all(type(v) is bytes for v in frame)
                   for frame in result)


def hand():
    opening = (b"Division 01 - provisional\n"
               b"GAME A E1 09:55 T01 2-1 T02\n"
               b"GAME B W1 10:00 T03 0-2 T04\n"
               b"GAME GOLD E1 10:45\n"
               b"GAME BRONZE W1 10:50")
    tied = opening.replace(b"2-1", b"2-2")
    moved = tied.replace(b"GOLD E1", b"GOLD W1").replace(b"BRONZE W1", b"BRONZE E1")
    late = moved.replace(b"09:55", b"10:15").replace(b"2-2", b"2-3")
    wider = late.replace(b"2-3", b"2-5")
    booked = wider.replace(b"10:45", b"11:10")
    payload = tuple((doc,) for doc in (opening, tied, moved, late, wider, booked,
                                       b"Revision\n" + booked, opening))
    start = (b"GOLD T01 v T04 at E1 10:50", b"BRONZE T02 v T03 at W1 10:50")
    delay = (b"GOLD T02 v T04 at W1 11:05", b"BRONZE T01 v T03 at E1 10:55")
    slot = (b"GOLD T02 v T04 at W1 11:10", b"BRONZE T01 v T03 at E1 10:55")
    expected = (start,
                (b"GOLD TBD v T04 at E1 10:50", b"BRONZE TBD v T03 at W1 10:50"),
                (b"GOLD TBD v T04 at W1 10:45", b"BRONZE TBD v T03 at E1 10:50"),
                delay, delay, slot, slot, start)
    assert example.direct(payload) == expected
    compare(payload, expected)


def main():
    name = example.label()
    assert type(name) is str and name.isascii() and 1 <= len(name) <= 70
    assert all(c.isalnum() or c in " -" for c in name)
    hand()
    previous = None
    for seed in (1, 2):
        streams = example.inputs(seed)
        assert streams == example.inputs(seed)
        assert type(streams) is dict and tuple(streams) == ("local", "turnover")
        assert streams["local"] != streams["turnover"]
        for name, payload in streams.items():
            assert previous is None or payload != previous[name]
            assert type(payload) is tuple and 8 <= len(payload) <= 32
            assert all(type(f) is tuple and len(f) == len(payload[0]) for f in payload)
            assert all(type(doc) is bytes for frame in payload for doc in frame)
            raw = sum(len(doc) for frame in payload for doc in frame)
            assert 40 * 1024 <= raw <= 300 * 1024
            size = len(repr(payload).encode())
            assert size < 250 * 1024
            expected = example.direct(payload)
            compare(payload, expected)
            print(seed, name, len(payload), "frames", raw, "bytes", size,
                  "repr bytes", len(repr(expected).encode()), "reply repr bytes")
        previous = streams
    print("PASS hand case and both streams in four modes")


if __name__ == "__main__":
    main()
