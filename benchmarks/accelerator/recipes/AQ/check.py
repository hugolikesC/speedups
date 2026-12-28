"""Check immutable timetable inputs and full proof sheets."""

from string import ascii_letters, digits

import example
from speedups.accelerator import Accelerator


def _row(card):
    assert type(card) is tuple and len(card) == 3
    code, departure, labels = card
    assert type(labels) is tuple and len(labels) == 2
    assert all(type(s) is str and s and s.isascii() for s in (code, departure, *labels))
    assert len(departure) == 4 and departure.isdigit()
    assert int(departure[:2]) < 24 and int(departure[2:]) < 60


def _validate(payload):
    assert type(payload) is tuple and len(payload) == 2
    setup, frames = payload
    assert type(setup) is tuple and len(setup) == 2
    k, initial = setup
    assert type(initial) is tuple and type(k) is int and 1 <= k <= len(initial)
    assert type(frames) is tuple and 8 <= len(frames) <= 32
    for card in initial:
        _row(card)
    for edits in frames:
        assert type(edits) is tuple
        touched = set()
        for edit in edits:
            assert type(edit) is tuple and len(edit) == 2
            slot, card = edit
            assert type(slot) is int and 0 <= slot < len(initial)
            assert slot not in touched
            touched.add(slot)
            _row(card)
    assert len(repr(payload).encode()) < 2**21


def _plain_result(result, k, n):
    assert type(result) is tuple and len(result) == n
    for frame in result:
        assert type(frame) is tuple and len(frame) == k
        for proof in frame:
            assert type(proof) is tuple and len(proof) == 3
            slot, width, card = proof
            assert type(slot) is int and type(width) is int
            _row(card)
    assert len(repr(result).encode()) < 2**20


def _reference(payload):
    (k, original), frames = payload
    cards = list(original)
    answers = []
    for edits in frames:
        for slot, card in edits:
            cards[slot] = card
        proofs = []
        for i, card in enumerate(cards):
            text = "".join(card[2])
            dots = 6 + 4 * len(text)
            dots += 2 * (text.count("M") + text.count("W"))
            dots -= 2 * (text.count("1") + text.count("I") + text.count(" "))
            proofs.append((i, dots, card))
        proofs.sort(key=lambda r: (-r[1], r[0]))
        answers.append(tuple(proofs[:k]))
    return tuple(answers)


def _compare(payload, expected, engines):
    _validate(payload)
    (k, _), frames = payload
    before = repr(payload)
    results = [example.direct(payload)]
    for engine in engines:
        results.append(example.integrated(engine, payload))
    for result in results:
        _plain_result(result, k, len(frames))
        assert result == expected
    assert repr(payload) == before


def _hand(engines):
    a = ("T100", "0900", ("M", "1"))
    b = ("T101", "0904", ("M", "1"))
    c = ("T102", "0910", ("II", "2"))
    d = ("T103", "0914", ("I", "1"))
    late = ("T100", "0901", ("M", "1"))
    short = ("T100", "0901", ("I", "1"))
    e = ("T102", "0910", ("WW", "2"))
    f = ("T103", "0914", ("WW", "2"))
    g = ("T102", "0910", ("MM", "2"))
    h = ("T101", "0904", ("I I", "BAY 1"))
    j = ("T103", "0914", ("MWM", "2"))
    frames = ((), ((0, late),), ((2, e),), ((0, short), (3, f)), ((2, g),),
              ((1, h),), ((3, j), (1, b)), ((3, d), (2, c), (0, a)))
    expected = (
        ((0, 14, a), (1, 14, b)),
        ((0, 14, late), (1, 14, b)),
        ((2, 22, e), (0, 14, late)),
        ((2, 22, e), (3, 22, f)),
        ((2, 22, g), (3, 22, f)),
        ((1, 28, h), (2, 22, g)),
        ((3, 28, j), (2, 22, g)),
        ((0, 14, a), (1, 14, b)),
    )
    _compare(((2, (a, b, c, d)), frames), expected, engines)


def main():
    name = example.label()
    assert type(name) is str and 1 <= len(name) <= 70
    assert all(c in ascii_letters + digits + " -" for c in name)
    engines = (Accelerator(), Accelerator(verify=True),
               Accelerator(strategy="direct"),
               Accelerator(strategy="reuse", capacity=3, verify=True))
    _hand(engines)
    previous = {}
    for seed in (1, 2):
        streams = example.inputs(seed)
        assert type(streams) is dict and tuple(streams) == ("local", "turnover")
        assert streams == example.inputs(seed)
        assert streams["local"] != streams["turnover"]
        for kind, payload in streams.items():
            assert payload != previous.get(kind)
            previous[kind] = payload
            (_, cards), frames = payload
            count = len(cards) + sum(map(len, frames))
            assert 500 <= count <= 5000
            expected = _reference(payload)
            _compare(payload, expected, engines)
            print(seed, kind, count, len(repr(payload)), len(repr(expected)))
        assert streams == example.inputs(seed)
    print("PASS")


if __name__ == "__main__":
    main()
