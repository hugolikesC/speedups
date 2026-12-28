"""Check the complete schedule for each revision."""

import example
from speedups.accelerator import Accelerator


def plain(value):
    if type(value) is tuple:
        for item in value:
            plain(item)
    else:
        assert type(value) in (str, bytes, int, bool, type(None))


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for got, want in zip(actual, expected):
            same(got, want)
    else:
        assert actual == expected, (actual, expected)


def check(payload, manual=None):
    plain(payload)
    (blocks, plans), frames = payload
    assert 8 <= len(frames) <= 32
    assert len(repr(payload).encode()) < 2 * 1024 * 1024
    expected = example.direct(payload)
    plain(expected)
    assert len(repr(expected).encode()) < 1024 * 1024
    assert type(expected) is tuple and len(expected) == len(frames)
    for frame in expected:
        assert type(frame) is tuple and len(frame) == len(plans)
        for answer, (limit, order) in zip(frame, plans):
            assert type(answer) is tuple and len(answer) == 2
            count, spare = answer
            assert type(count) is type(spare) is int
            assert 0 <= count <= len(order) and 0 <= spare <= limit
    if manual is not None:
        same(expected, manual)
    for engine in (Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True), Accelerator()):
        same(example.integrated(engine, payload), expected)


def hand():
    blocks = (("first", 1, b"BCB"), ("next", 1, b"BB"), ("other", 2, b"C"))
    plans = ((105, ("first", "next")), (265, ("first", "next", "other")),
             (164, ("other", "first")))
    frames = (
        (),
        (("first", 1, 2, b""),),
        (("next", 2, 2, b"C"),),
        (("first", 1, 2, b"C"),),
        (("next", 2, 3, b""),),
        (("first", 1, 2, b""),),
        (("first", 0, 1, b""), ("other", 0, 1, b"")),
        (("first", 0, 0, b"C"),),
    )
    # The initial two blocks need 60 + 3 + 75 + 85 + 2 + 40 = 265.
    # Deleting the middle C removes two changes and a second of action.
    manual = (
        ((0, 105), (2, 0), (1, 3)),
        ((2, 1), (3, 55), (1, 3)),
        ((1, 3), (3, 54), (1, 3)),
        ((0, 105), (1, 58), (1, 3)),
        ((0, 105), (2, 1), (1, 3)),
        ((2, 2), (3, 56), (1, 3)),
        ((2, 3), (3, 58), (1, 4)),
        ((0, 105), (2, 2), (1, 4)),
    )
    check(((blocks, plans), frames), manual)


def main():
    label = example.label()
    assert type(label) is str and label.isascii() and 1 <= len(label) <= 70
    assert all(c.isalnum() or c in " -" for c in label)
    hand()
    seen = set()
    for seed in (1, 2):
        data = example.inputs(seed)
        again = example.inputs(seed)
        assert type(data) is dict and tuple(data) == tuple(again) == ("local", "turnover")
        for kind, payload in data.items():
            same(payload, again[kind])
            assert payload not in seen
            seen.add(payload)
            check(payload)
            same(payload, again[kind])


if __name__ == "__main__":
    main()
