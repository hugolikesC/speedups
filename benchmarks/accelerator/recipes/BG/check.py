"""Check ordered requests, display fallback and pagination on complete revisions."""

import re

import example
from speedups.accelerator import Accelerator


def _plain(value):
    if type(value) is tuple:
        for part in value:
            _plain(part)
    else:
        assert value is None or type(value) in (str, bytes, int, bool)


def _same(left, right):
    assert type(left) is type(right)
    if type(left) is tuple:
        assert len(left) == len(right)
        for a, b in zip(left, right):
            _same(a, b)
    else:
        assert left == right


def _check(payload, hand=None):
    _plain(payload)
    original = repr(payload)
    assert len(original.encode()) < 2**21
    (slots, exhibits, screens), frames = payload
    assert 8 <= len(frames) <= 32
    fields = dict(exhibits)
    fields.update(screens)
    assert len(fields) == len(exhibits) + len(screens)
    assert all(re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", code) for code, _ in exhibits)
    expected = example.direct(payload)
    assert type(expected) is tuple and len(expected) == len(frames)
    assert len(repr(expected).encode()) < 2**20
    _plain(expected)
    if hand is not None:
        _same(expected, hand)
    for (draft, edits), reply in zip(frames, expected):
        assert type(draft) is bytes
        assert len(edits) == len(dict(edits))
        fields.update(edits)
        assert len(reply) == len({code for code, _ in reply}) == slots
        for code, (room, pages) in reply:
            target, caption = fields[code]
            assert room == (target if fields[target] is not None else "Proof")
            width, height = fields[room]
            assert all(0 < len(page) <= height for page in pages)
            lines = tuple(line for page in pages for line in page)
            assert all(type(line) is str and len(line) <= width for line in lines)
            assert " ".join(lines) == caption
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        _same(example.integrated(engine, payload), expected)
        assert repr(payload) == original


def _hand():
    # The order V2, A, _B deliberately differs from byte order.
    exhibits = (("V2", ("Clay", "red blue gold")), ("A", ("Print", "ink on wax")),
                ("_B", ("Clay", "oak box")))
    screens = (("Clay", (8, 1)), ("Print", (6, 2)), ("Proof", (13, 2)))
    first = b"A[A] V2! _B 7_B 7_B _Bextra a v2"
    second = b"_B._B\xffV2"
    frames = (
        (first, ()),
        (first, (("Clay", None),)),
        (second, (("Proof", (5, 2)),)),
        (second, (("Clay", (8, 1)),)),
        (b"", ()),
        (b"V2_A V2_A A\0_B _B", (("_B", ("Print", "oak box")),)),
        (b"V2 A", (("Print", None),)),
        (b"V2 A _B _B", (("Print", (6, 2)),)),
    )
    vase = ("V2", ("Clay", (("red blue",), ("gold",))))
    ink = ("A", ("Print", (("ink on", "wax"),)))
    box = ("_B", ("Clay", (("oak box",),)))
    proof_vase = ("V2", ("Proof", (("red blue gold",),)))
    small_vase = ("V2", ("Proof", (("red", "blue"), ("gold",))))
    small_box = ("_B", ("Proof", (("oak", "box"),)))
    small_ink = ("A", ("Proof", (("ink", "on"), ("wax",))))
    moved = ("_B", ("Print", (("oak", "box"),)))
    hand = ((ink, vase), (ink, proof_vase), (small_box, small_vase), (box, vase),
            (vase, ink), (moved, ink), (vase, small_ink), (moved, vase))
    _check(((2, exhibits, screens), frames), hand)


def main():
    name = example.label()
    assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,70}", name)
    _hand()
    previous = {}
    for seed in (1, 2):
        streams = example.inputs(seed)
        assert type(streams) is dict and tuple(streams) == ("local", "turnover")
        assert streams == example.inputs(seed)
        assert streams["local"] != streams["turnover"]
        for kind, payload in streams.items():
            assert payload != previous.get(kind)
            previous[kind] = payload
            _check(payload)
            total = sum(len(document) for document, _ in payload[1])
            assert 40 * 1024 <= total <= 300 * 1024
            print(seed, kind, len(payload[1]), "frames", total, "document bytes")


if __name__ == "__main__":
    main()
