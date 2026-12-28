"""Check all card text, field selection, tag names and character offsets."""

import example
from speedups.accelerator import Accelerator


def _same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for left, right in zip(actual, expected):
            _same(left, right)
    else:
        assert type(expected) in (str, int, bytes, bool, type(None))
        assert actual == expected, (actual, expected)


def _check(payload, hand=None):
    size = len(repr(payload).encode())
    assert size < 2 * 1024**2
    initial, frames = payload
    assert 8 <= len(frames) <= 32
    expected = example.direct(payload)
    if hand is not None:
        _same(expected, hand)
    assert len(expected) == len(frames)
    for (_, tickets), cards in zip(frames, expected):
        assert tuple(card[0] for card in cards) == tickets
        for _, text, marks in cards:
            for name, (start, end) in marks:
                assert text[start:end] == "#" + name
    answer_size = len(repr(expected).encode())
    assert answer_size < 1024**2

    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        _same(example.integrated(engine, payload), expected)
    return size, answer_size


def _hand():
    request = ("B1", "felt", 3, "Press AM", "#rush")
    initial = (("T1", request), ("T2", request), ("felt", "A1"),
               ("A1", (2, "Check #bin.")), ("C2", (0, "Étage 2")),
               ("Press AM", ("B2", "See #desk.")), ("Punch PM", (None, "In case.")))
    frames = (
        ((), ("T1",)),
        ((("C2", (4, "Étage 2")),), ("T1", "T2")),
        ((("felt", "C2"), ("Press AM", ("B1", "See #desk."))), ("T2", "T1")),
        ((("A1", (9, "Closed.")), ("C2", (8, "Étage 2"))), ("T1",)),
        ((("C2", (0, "Étage 2")),), ()),
        ((("Press AM", (None, "Ask #tool-room and #rush!")),), ("T2", "T2")),
        ((("T1", ("B1", "felt", 3, "Punch PM", "Box #3.")),), ("T1", "T2")),
        ((), ("T2", "T1")),
    )
    first = ("B1 | 3 felt from A1 (short 1)\nPress AM (busy)\n#rush\nCheck #bin.\nSee #desk.",
             (("rush", (46, 51)), ("bin", (58, 62)), ("desk", (68, 73))))
    ready = ("B1 | 3 felt from C2 (ready)\nPress AM (booked)\n#rush\nÉtage 2\nSee #desk.",
             (("rush", (46, 51)), ("desk", (64, 69))))
    short = ("B1 | 3 felt from C2 (short 3)\nPress AM (open)\n#rush\nÉtage 2\n"
             "Ask #tool-room and #rush!",
             (("rush", (46, 51)), ("tool-room", (64, 74)), ("rush", (79, 84))))
    moved = ("B1 | 3 felt from C2 (short 3)\nPunch PM (open)\nBox #3.\nÉtage 2\nIn case.", ())
    hand = (
        (("T1", *first),),
        (("T1", *first), ("T2", *first)),
        (("T2", *ready), ("T1", *ready)),
        (("T1", *ready),),
        (),
        (("T2", *short), ("T2", *short)),
        (("T1", *moved), ("T2", *short)),
        (("T2", *short), ("T1", *moved)),
    )
    _check((initial, frames), hand)


def main():
    _hand()
    label = example.label()
    assert 1 <= len(label) <= 70 and label.isascii()
    assert all(c.isalnum() or c in " -" for c in label)
    previous = None
    for seed in (1, 2):
        streams = example.inputs(seed)
        repeat = example.inputs(seed)
        assert tuple(streams) == tuple(repeat) == ("local", "turnover")
        assert streams["local"] != streams["turnover"]
        for name, payload in streams.items():
            _same(payload, repeat[name])
            assert previous is None or payload != previous[name]
            items = sum(len(tickets) for _, tickets in payload[1])
            assert 500 <= items <= 5000
            print(seed, name, items, *_check(payload))
        previous = streams
    print("Workshop checks passed")


if __name__ == "__main__":
    main()
