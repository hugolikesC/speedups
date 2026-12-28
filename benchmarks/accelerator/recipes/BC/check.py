"""Check complete print queues, including the character offsets after wrapping."""

import re

import example
from speedups.accelerator import Accelerator


def immutable(value):
    if type(value) is tuple:
        for item in value:
            immutable(item)
    else:
        assert type(value) in (int, str, bytes, bool, type(None))


def compare(payload, hand_answer=None):
    immutable(payload)
    raw = repr(payload).encode()
    assert len(raw) < 2 * 1024 * 1024
    setup, frames = payload
    assert 8 <= len(frames) <= 32
    expected = example.direct(payload)
    if hand_answer is not None:
        assert expected == hand_answer
    immutable(expected)
    encoded = repr(expected).encode()
    assert len(encoded) < 1024 * 1024
    fields = dict(setup)
    for (queue, edits), results in zip(frames, expected, strict=True):
        fields.update(edits)
        for title, (proof, marks) in zip(queue, results, strict=True):
            bay = fields[title]
            width, height, route = fields[bay]
            lines = proof.splitlines()
            assert lines[0] == f"{bay} | {title.upper()}"
            assert len(lines) <= height and max(map(len, lines)) <= width
            assert " ".join(lines[1:]).endswith(route)
            for letter, (start, end) in marks:
                assert proof[start:end].replace("\n", " ") == "Gate " + letter
    for engine in (
        Accelerator(),
        Accelerator(verify=True),
        Accelerator(strategy="direct"),
        Accelerator(strategy="reuse", capacity=3, verify=True),
    ):
        result = example.integrated(engine, payload)
        immutable(result)
        assert result == expected and repr(result).encode() == encoded
        assert repr(payload).encode() == raw
    return len(raw), len(encoded)


def hand():
    setup = (
        ("Iris", "B1"), ("note/Iris", "Gate B"),
        ("B1", (12, 3, "Meet at Gate A.")), ("B2", (16, 3, "Use Gate C.")),
    )
    one = ("Iris",)
    frames = (
        (one, ()),
        (one * 2, (("Iris", "B2"),)),
        (one, (("B1", (12, 2, "Pond path.")),)),
        ((), (("B2", (16, 2, "Use Gate C.")),)),
        (one, ()),
        (one, (("note/Iris", "Gate D"),)),
        (one, (("B2", (16, 3, "Use Gate C.")),)),
        (one, (("Iris", "B1"),)),
    )
    split = ("B1 | IRIS\nMeet at Gate\nA.", (("A", (18, 24)),))
    both = ("B2 | IRIS\nGate B\nUse Gate C.", (("B", (10, 16)), ("C", (21, 27))))
    short = ("B2 | IRIS\nUse Gate C.", (("C", (14, 20)),))
    edited = ("B2 | IRIS\nGate D\nUse Gate C.", (("D", (10, 16)), ("C", (21, 27))))
    pond = ("B1 | IRIS\nPond path.", ())
    compare((setup, frames), (
        (split,), (both, both), (both,), (), (short,), (short,), (edited,), (pond,),
    ))


def main():
    assert re.fullmatch(r"[A-Za-z0-9 -]{1,70}", example.label())
    hand()
    seen = set()
    for seed in (1, 2):
        data = example.inputs(seed)
        assert tuple(data) == ("local", "turnover") and data == example.inputs(seed)
        for name, payload in data.items():
            assert payload not in seen
            seen.add(payload)
            count = sum(len(queue) for queue, edits in payload[1])
            assert 500 <= count <= 5000
            sizes = compare(payload)
            print(seed, name, count, "signs, input and output bytes", *sizes)
    print("Hand case and all four engine configurations passed")


if __name__ == "__main__":
    main()
