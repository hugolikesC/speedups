"""Verify fixture cards, score edits, types and deterministic generation."""

import example
from speedups.accelerator import Accelerator


def immutable(value):
    if type(value) is tuple:
        for x in value:
            immutable(x)
    else:
        assert type(value) in (bytes, str, int, bool, type(None))


def equal(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            equal(a, b)
    else:
        assert actual == expected, (actual, expected)


def check(payload, hand=None):
    immutable(payload)
    size = len(repr(payload).encode())
    assert size < 2 * 1024**2
    setup, frames = payload
    expected = example.direct(payload)
    immutable(expected)
    assert type(expected) is tuple and len(expected) == len(frames)
    assert all(type(row) is tuple and len(row) == len(setup) for row in expected)
    output_size = len(repr(expected).encode())
    assert output_size < 1024**2
    if hand is not None:
        equal(expected, hand)
    for engine in (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        equal(example.integrated(engine, payload), expected)
    return size, output_size


def hand_case():
    first = b"Q1 09:59 H2\n"
    book = first + b"Q4 00:04 A2\n"
    setup = (("H", "A", "V", 600, "North", "South", book),)
    digit, side, end = len(first) - 2, len(book) - 3, len(book)
    frames = (
        ((), (), ()),
        (((0, digit, digit + 1, b"3"),), ((0, 610),), (("A", "East"),)),
        (((0, digit, digit + 1, b"1"),), (), (("H", "Park"),)),
        (((0, side, side + 1, b"H"),), ((0, 615),), ()),
        (((0, end, end, b"!"),), (), ()),
        (((0, end, end + 1, b""), (0, digit, digit + 1, b"M")), (), ()),
        ((), (), (("A", "West"),)),
        ((), (), (("H", "Main"),)),
    )
    expected = (
        ((0, 0, False, 600, "V", None, None),),
        ((0, 1, False, 610, "V", "H", "North"),),
        ((0, -1, False, 610, "V", "A", "East"),),
        ((0, 3, False, 615, "V", "H", "Park"),),
        ((0, 3, True, 615, "V", "H", "Park"),),
        ((0, 2, False, 615, "V", "H", "Park"),),
        ((0, 2, False, 615, "V", "H", "Park"),),
        ((0, 2, False, 615, "V", "H", "Main"),),
    )
    check((setup, frames), expected)


def main():
    name = example.label()
    assert type(name) is str and 1 <= len(name) <= 70 and name.isascii()
    assert all(c.isalnum() or c in " -" for c in name)
    hand_case()
    previous = None
    for seed in (1, 2):
        streams = example.inputs(seed)
        assert type(streams) is dict and tuple(streams) == ("local", "turnover")
        assert streams == example.inputs(seed)
        assert streams["local"] != streams["turnover"]
        for mode, payload in streams.items():
            assert previous is None or payload != previous[mode]
            assert 8 <= len(payload[1]) <= 32
            size, output_size = check(payload)
            print(seed, mode, "input bytes", size, "reply bytes", output_size)
        previous = streams


if __name__ == "__main__":
    main()
