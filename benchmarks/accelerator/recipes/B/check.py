"""Check proof positions, exact output types and full revision sequences."""

import re

from speedups.accelerator import Accelerator

import example


def validate(payload, answer):
    assert type(answer) is tuple and len(answer) == len(payload)
    assert len(repr(answer).encode("utf-8")) < 1024**2
    for documents, winners in zip(payload, answer):
        assert type(winners) is tuple and len(winners) <= 3
        for row in winners:
            assert type(row) is tuple and len(row) == 5
            doc, span, job, version, signed = row
            assert type(doc) is int and 0 <= doc < len(documents)
            assert type(span) is tuple and len(span) == 2
            start, end = span
            assert type(start) is int and type(end) is int
            assert 0 <= start < end <= len(documents[doc])
            assert all(type(x) is str for x in (job, version, signed))
            assert documents[doc][start:end] == version
            assert re.fullmatch(r"J[0-9]{5}", job)
            assert re.fullmatch(r"[0-9]{2}", version)
            assert re.fullmatch(r"[0-9]{2}", signed)


def compare(payload, hand_answer=None):
    assert type(payload) is tuple and 8 <= len(payload) <= 32
    for documents in payload:
        assert type(documents) is tuple
        assert all(type(s) is str for s in documents)
    before = repr(payload)
    assert len(before.encode("utf-8")) < 2 * 1024**2
    expected = example.direct(payload)
    validate(payload, expected)
    if hand_answer is not None:
        assert expected == hand_answer
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        result = example.integrated(engine, payload)
        validate(payload, result)
        assert result == expected
    assert repr(payload) == before


def hand():
    # Ream counts and revision gaps for a through e are (2,1), (1,3),
    # (2,3), (2,3) and (2,1). Each odd-length copy starts on a new sheet.
    a = "WAIT J10001 v02 signed v01 251 copies 3 pages"
    b = "WAIT J10002 v05 signed v02 500 copies 2 pages"
    c = "WAIT J10003 v04 signed v01 250 copies 5 pages"
    d = "WAIT J10004 v06 signed v03 375 copies 4 pages"
    e = "WAIT J10005 v02 signed v01 251 copies 3 pages"
    ready = "READY J10006 v01 signed v01 9000 copies 88 pages"
    pair = c + "\n" + d
    first = ("Café\n" + a + "\n" + b, pair, e)
    # The entire sequence of scoring inputs stays equal while the third
    # winner's job and character offsets change.
    moved = ("New tray\n" + e + "\n" + b, pair, a)
    changed = ("Café\nWAIT J10001 v03 signed v01 500 copies 5 pages", pair, e)
    payload = (first, moved, changed, (b, a), (ready, b), ("", ready), (),
               (pair, pair, first[0]), first)

    left = (1, (13, 15), "J10003", "04", "01")
    right = (1, (59, 61), "J10004", "06", "03")
    initial = (left, right, (0, (18, 20), "J10001", "02", "01"))
    compare(payload, (
        initial,
        (left, right, (0, (22, 24), "J10005", "02", "01")),
        ((0, (18, 20), "J10001", "03", "01"), left, right),
        ((1, (13, 15), "J10001", "02", "01"),
         (0, (13, 15), "J10002", "05", "02")),
        ((1, (13, 15), "J10002", "05", "02"),),
        (), (),
        ((0, (13, 15), "J10003", "04", "01"),
         (0, (59, 61), "J10004", "06", "03"), left),
        initial,
    ))


def main():
    label = example.label()
    assert type(label) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,70}", label)
    hand()
    previous = None
    for seed in (1, 2):
        cases = example.inputs(seed)
        assert type(cases) is dict and tuple(cases) == ("local", "turnover")
        assert cases == example.inputs(seed)
        assert cases["local"] != cases["turnover"]
        for name, payload in cases.items():
            if previous is not None:
                assert payload != previous[name]
            size = sum(len(text.encode("utf-8")) for frame in payload for text in frame)
            assert 40 * 1024 <= size <= 300 * 1024
            for old, new in zip(payload, payload[1:]):
                changed = sum(a != b for a, b in zip(old, new))
                assert len(old) == len(new)
                assert changed == (1 if name == "local" else len(new))
            compare(payload)
        previous = cases


if __name__ == "__main__":
    main()
