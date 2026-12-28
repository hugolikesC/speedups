"""End-to-end checks for the library notices and character-offset map links."""

import re

import example
from speedups.accelerator import Accelerator


def validate(value):
    if type(value) is tuple:
        for child in value:
            validate(child)
    elif type(value) not in (int, str, bool, bytes, type(None)):
        raise AssertionError(("unsupported value", type(value)))


def exact(actual, expected):
    if type(actual) is not type(expected):
        raise AssertionError(("wrong type", type(actual), type(expected)))
    if type(expected) is tuple:
        if len(actual) != len(expected):
            raise AssertionError(("length", len(actual), len(expected)))
        for a, b in zip(actual, expected):
            exact(a, b)
    elif actual != expected:
        raise AssertionError(("value", actual, expected))


def hand():
    initial = (("s", ("shelf", (5, 9), "stack")),
               ("h", ("hold", "queued", "desk")),
               ("b", ("booking", ("Maps", 540, 45), "room")),
               ("stack", ((1, "S", 5), None)), ("desk", ((2, "D", 3), None)),
               ("room", ((3, "R", 4), None)), ("east", (4, "R", 9)), ("west", (4, "R", 9)))
    frames = (
        ((("room", ((3, "R", 4), "east")),), ("s", "h", "b", "s")),
        ((("desk", ((1, "D", 12), None)),), ()),
        ((("room", ((3, "R", 4), "west")),), ("b", "h")),
        ((("west", (2, "R", 11)), ("h", ("hold", "ready", "desk"))), ("h", "b")),
        ((("room", ((3, "R", 4), None)),), ("b",)))
    shelf = ("Books 005–009 at L1-S05.", ((17, 23, 1, "S05"),))
    queued = ("Hold queued.", ())
    moved = ("Maps 09:00–09:45 moved from\n  L3-R04 to L4-R09.",
             ((30, 36, 3, "R04"), (40, 46, 4, "R09")))
    changed = ("Maps 09:00–09:45 moved from\n  L3-R04 to L2-R11.",
               ((30, 36, 3, "R04"), (40, 46, 2, "R11")))
    pickup = ("Hold pickup at L1-D12.", ((15, 21, 1, "D12"),))
    restored = ("Maps 09:00–09:45 at L3-R04.", ((20, 26, 3, "R04"),))
    expected = ((shelf, queued, moved, shelf), (), (moved, queued),
                (pickup, changed), (restored,))
    return (initial, frames), expected


def compare(payload, expected):
    saved = []
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        answer = example.integrated(engine, payload)
        exact(answer, expected)
        saved.append(answer)
    for answer in saved:
        exact(answer, expected)


def stream(payload):
    validate(payload)
    original = repr(payload)
    size = len(original.encode("utf-8"))
    assert size < 2 * 1024**2
    initial, frames = payload
    assert len(dict(initial)) == len(initial)
    assert 8 <= len(frames) <= 32
    n = sum(len(slots) for changes, slots in frames)
    assert 500 <= n <= 5000
    expected = example.direct(payload)
    validate(expected)
    assert len(expected) == len(frames)
    result_size = len(repr(expected).encode("utf-8"))
    assert result_size < 1024**2
    unique = set()
    link_counts = set()
    for (changes, slots), cards in zip(frames, expected):
        assert len(dict(changes)) == len(changes)
        assert len(cards) == len(slots)
        for text, links in cards:
            unique.add(text)
            link_counts.add(len(links))
            assert all(len(line) <= 32 for line in text.splitlines())
            previous = 0
            for start, end, floor, bay in links:
                assert previous <= start < end <= len(text)
                assert text[start:end] == f"L{floor}-{bay}"
                previous = end
    assert link_counts == {0, 1, 2}
    compare(payload, expected)
    assert repr(payload) == original
    return n, len(unique), size, result_size


if __name__ == "__main__":
    assert type(example.label()) is str
    assert re.fullmatch(r"[A-Za-z0-9 -]{1,70}", example.label())
    payload, expected = hand()
    exact(example.direct(payload), expected)
    compare(payload, expected)
    previous = None
    print("seed case cards distinct-texts input-bytes output-bytes")
    for seed in (1, 2):
        inputs = example.inputs(seed)
        assert type(inputs) is dict and tuple(inputs) == ("local", "turnover")
        again = example.inputs(seed)
        for name, payload in inputs.items():
            exact(again[name], payload)
            if previous is not None:
                assert payload != previous[name]
            print(seed, name, *stream(payload))
        previous = inputs
    print("PASS")
