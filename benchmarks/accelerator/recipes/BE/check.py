"""Check navigation targets, score ties and equivalence under public strategies."""

import re

import example
from speedups.accelerator import Accelerator


def _bytes(value):
    return len(repr(value).encode("utf-8"))


def _targets(payload, replies):
    assert type(replies) is tuple and len(replies) == len(payload)
    assert _bytes(replies) < 2**20
    for sheets, result in zip(payload, replies):
        assert type(result) is tuple and len(result) == 3
        seen = set()
        for target in result:
            assert type(target) is tuple and len(target) == 5
            gallery, start, end, code, title = target
            assert type(gallery) is type(start) is type(end) is int
            assert type(code) is type(title) is str
            assert 0 <= gallery < len(sheets)
            text = sheets[gallery]
            assert 0 <= start < end <= len(text)
            assert (gallery, start) not in seen
            seen.add((gallery, start))
            line = text.rfind("\n", 0, start) + 1
            assert text[line:start] == f"DISPLAY {code} | {title} | "
            assert "\n" not in text[start:end]
            assert end == len(text) or text[end] == "\n"


def _compare(payload, hand=None):
    before = repr(payload)
    assert type(payload) is tuple and 8 <= len(payload) <= 32
    assert _bytes(payload) < 2**21
    for sheets in payload:
        assert type(sheets) is tuple and all(type(s) is str for s in sheets)
    reference = example.direct(payload)
    _targets(payload, reference)
    if hand is not None:
        assert reference == hand, (reference, hand)
    assert before == repr(payload)
    for engine in (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        got = example.integrated(engine, payload)
        _targets(payload, got)
        assert got == reference
        assert before == repr(payload)
    return reference


def _hand():
    east = ("DISPLAY AA-0001 | A | Ink on paper.\n"
            "RESERVE AA-0009 | Z | Etching plate ink.\n"
            "DISPLAY AA-0002 | B | Woodcut block.\n")
    west = ("DISPLAY BB-0001 | C | Etching plate ink.\n"
            "DISPLAY BB-0002 | D | Etching plate ink.\n")
    shown = east.replace("RESERVE", "DISPLAY")
    moved = "Étage\n" + west
    extra = "DISPLAY CC-0001 | F | Etching plate ink."
    long_text = ("A WOODCUT, block and ink show how a simple design grows from a "
                 "single line into a field of repeating shapes.")
    short_text = long_text.replace("simple ", "")
    prefix = "DISPLAY DD-0001 | P | "
    assert len(long_text.split()) == 21 and len(short_text.split()) == 20
    payload = ((east, west), (east, moved), (shown, moved), (moved, shown, extra),
               ("", shown), (shown,), (prefix + long_text, east, west),
               (prefix + short_text, east, west))
    # C, D and the displayed Z score 15. B scores 13 and A scores 3.
    # P moves from 14 to 15, winning the tie on its earlier position.
    answers = (
        ((1, 22, 40, "BB-0001", "C"), (1, 63, 81, "BB-0002", "D"),
         (0, 99, 113, "AA-0002", "B")),
        ((1, 28, 46, "BB-0001", "C"), (1, 69, 87, "BB-0002", "D"),
         (0, 99, 113, "AA-0002", "B")),
        ((0, 58, 76, "AA-0009", "Z"), (1, 28, 46, "BB-0001", "C"),
         (1, 69, 87, "BB-0002", "D")),
        ((0, 28, 46, "BB-0001", "C"), (0, 69, 87, "BB-0002", "D"),
         (1, 58, 76, "AA-0009", "Z")),
        ((1, 58, 76, "AA-0009", "Z"), (1, 99, 113, "AA-0002", "B"),
         (1, 22, 35, "AA-0001", "A")),
        ((0, 58, 76, "AA-0009", "Z"), (0, 99, 113, "AA-0002", "B"),
         (0, 22, 35, "AA-0001", "A")),
        ((2, 22, 40, "BB-0001", "C"), (2, 63, 81, "BB-0002", "D"),
         (0, 22, 22 + len(long_text), "DD-0001", "P")),
        ((0, 22, 22 + len(short_text), "DD-0001", "P"),
         (2, 22, 40, "BB-0001", "C"), (2, 63, 81, "BB-0002", "D")),
    )
    _compare(payload, answers)


def main():
    name = example.label()
    assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,70}", name)
    _hand()
    previous = {}
    for seed in (1, 2):
        cases = example.inputs(seed)
        assert type(cases) is dict and tuple(cases) == ("local", "turnover")
        assert cases == example.inputs(seed) and cases["local"] != cases["turnover"]
        for mode, payload in cases.items():
            assert type(mode) is str and payload != previous.get(mode)
            replies = _compare(payload)
            docs = [text for frame in payload for text in frame]
            if mode == "local":
                assert all(sum(x != y for x, y in zip(a, b)) == 1
                           for a, b in zip(payload, payload[1:]))
            else:
                assert len(set(docs)) == len(docs)
            print(seed, mode, len(payload), "frames,", len(set(docs)), "unique sheets of",
                  len(docs), "and", len(set(replies)), "distinct shortlists,",
                  _bytes(payload), _bytes(replies), "input and output bytes")
        previous = cases
    print("PASS hand answers and four accelerator configurations")


if __name__ == "__main__":
    main()
