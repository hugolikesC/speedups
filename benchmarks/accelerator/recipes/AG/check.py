"""Exercise the theatre example with the public accelerator settings."""

import re

import example
from speedups.accelerator import Accelerator


def _immutable(data):
    if type(data) is tuple:
        for item in data:
            _immutable(item)
    else:
        assert type(data) in (int, str, bytes, bool, type(None))


def _size(data):
    return len(repr(data).encode("utf-8"))


def _check_rows(payload, replies):
    _immutable(replies)
    assert _size(replies) < 1024 * 1024
    assert type(replies) is tuple and len(replies) == len(payload[1])
    for (_, order), rows in zip(payload[1], replies):
        assert type(rows) is tuple and len(rows) == len(order)
        for expected, (cue, card, calls) in zip(order, rows):
            assert cue == expected and type(cue) is type(card) is str
            assert type(calls) is tuple
            previous = 0
            for (start, end), department, seconds in calls:
                assert type(start) is type(end) is type(seconds) is int
                assert type(department) is str and previous <= start < end <= len(card)
                assert card[start:end] == f"@{department}({seconds:+d}s)"
                previous = end


def _compare(payload, hand=None):
    _immutable(payload)
    before = repr(payload)
    assert _size(payload) < 2 * 1024 * 1024
    setup, frames = payload
    assert len(dict(setup)) == len(setup) and 8 <= len(frames) <= 32
    for changes, order in frames:
        assert len(dict(changes)) == len(changes)
        assert type(order) is tuple
    expected = example.direct(payload)
    assert repr(payload) == before
    _check_rows(payload, expected)
    if hand is not None:
        assert expected == hand
    for engine in (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        actual = example.integrated(engine, payload)
        _check_rows(payload, actual)
        assert actual == expected and repr(payload) == before
    return _size(payload), _size(expected)


def _hand():
    quick = ((16, 30, 24), "@LX(-5s)", "@DECK(+0s)")
    slow = ((16, 31, 24), "@LX(-5s)", "@DECK(+0s)")
    tape = ((10, 11, 13), "Café @FX(+2s)", "Extend.")
    joined = ((10, 11, 13), "Café@FX(+2s)", "Extend.")
    setup = (("A", ("wagon", 30)), ("B", ("marks", 30)),
             ("wagon", quick), ("marks", tape))
    frames = (
        ((), ("A", "B", "A")),
        ((("wagon", slow),), ("A",)),
        ((("A", ("marks", 30)),), ("B", "A")),
        ((("wagon", quick),), ("A",)),
        ((("marks", joined),), ("A", "B")),
        ((("B", ("wagon", 30)),), ("B",)),
        ((("A", ("wagon", 30)), ("wagon", slow)), ()),
        ((), ("B", "B", "A")),
    )
    normal = ("Change 30s / slot 30s\n@LX(-5s)", (((22, 30), "LX", -5),))
    extended = ("Change 45s / slot 30s\n@LX(-5s)\nHold 15s. @DECK(+0s)",
                (((22, 30), "LX", -5), ((41, 51), "DECK", 0)))
    marked = ("Change 15s / slot 30s\nCafé @FX(+2s)", (((27, 35), "FX", 2),))
    ignored = ("Change 15s / slot 30s\nCafé@FX(+2s)", ())
    hand = (
        (("A", *normal), ("B", *marked), ("A", *normal)),
        (("A", *extended),),
        (("B", *marked), ("A", *marked)),
        (("A", *marked),),
        (("A", *ignored), ("B", *ignored)),
        (("B", *normal),),
        (),
        (("B", *extended), ("B", *extended), ("A", *extended)),
    )
    _compare((setup, frames), hand)


def main():
    name = example.label()
    assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,70}", name)
    _hand()
    prior = []
    for seed in (1, 2):
        data = example.inputs(seed)
        assert type(data) is dict and tuple(data) == ("local", "turnover")
        assert data == example.inputs(seed)
        for kind, payload in data.items():
            assert payload not in prior
            prior.append(payload)
            total = sum(len(order) for changes, order in payload[1])
            assert 500 <= total <= 5000
            sizes = _compare(payload)
            print(seed, kind, total, "cards", sizes, "input and reply bytes")
    print("PASS hand example and four streams under all four settings")


if __name__ == "__main__":
    main()
