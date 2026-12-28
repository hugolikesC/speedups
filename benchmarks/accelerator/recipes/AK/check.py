"""Check complete station boards using the reference package on PYTHONPATH."""

import re

import example
from speedups.accelerator import Accelerator


def _immutable(value):
    if type(value) is tuple:
        for child in value:
            _immutable(child)
    else:
        assert type(value) in (str, bytes, int, bool, type(None))


def _check(payload, hand=None):
    _immutable(payload)
    (roster, k), frames = payload
    assert 8 <= len(frames) <= 32 and 1 <= k <= len(roster)
    snapshot = repr(payload)
    assert len(snapshot.encode()) < 2 * 1024**2
    expected = example.direct(payload)
    if hand is not None:
        assert expected == hand
    assert len(repr(expected).encode()) < 1024**2
    assert type(expected) is tuple and len(expected) == len(frames)
    for board in expected:
        assert type(board) is tuple and len(board) == k
        assert all(type(card) is str for card in board)
        assert len({card.split()[0] for card in board}) == k

    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        result = example.integrated(engine, payload)
        _immutable(result)
        assert result == expected
        assert repr(payload) == snapshot


def _hand():
    roster = (("OAK", "Oak Halt", 1, None), ("BAY", "Bay Pier", 2, None),
              ("FEN", "Fen Road", 2, None))
    a = b"Train T001 BAY 0810 OAK 0814\nTrain T002 FEN 0815 BAY 0819\n"
    b = b"Train T001 FEN 0810 BAY 0814\nTrain T002 BAY 0815 FEN 0819\n"
    c = b"Train T001 OAK 0810 FEN 0814\nTrain T002 FEN 0815 BAY 0819\n"
    frames = (
        (a, ()),
        (a, (("BAY.temporary", 3), ("FEN.label", "Fen Rd"))),
        (b, (("BAY.usual", 1),)),
        (b, (("BAY.temporary", None),)),
        (b, (("FEN.temporary", 3), ("OAK.label", "Oak"))),
        (b"", ()),
        (c, (("FEN.temporary", None),)),
        (c, (("FEN.usual", 1), ("OAK.temporary", 3))),
    )
    expected = (
        ("BAY  BAY PIER  P2", "OAK  OAK HALT  P1"),
        ("BAY  BAY PIER  P3", "OAK  OAK HALT  P1"),
        ("BAY  BAY PIER  P3", "FEN  FEN RD  P2"),
        ("BAY  BAY PIER  P1", "FEN  FEN RD  P2"),
        ("BAY  BAY PIER  P1", "FEN  FEN RD  P3"),
        ("OAK  OAK  P1", "BAY  BAY PIER  P1"),
        ("FEN  FEN RD  P2", "OAK  OAK  P1"),
        ("FEN  FEN RD  P1", "OAK  OAK  P3"),
    )
    _check(((roster, 2), frames), expected)


def main():
    name = example.label()
    assert type(name) is str and re.fullmatch(r"[a-zA-Z0-9 -]{1,70}", name)
    _hand()
    seen = []
    for seed in (1, 2):
        cases = example.inputs(seed)
        assert tuple(cases) == ("local", "turnover")
        assert cases == example.inputs(seed)
        for payload in cases.values():
            assert payload not in seen
            seen.append(payload)
            documents = [data for data, _ in payload[1]]
            assert 40 * 1024 <= sum(map(len, documents)) <= 300 * 1024
            assert len(repr(payload).encode()) < 250 * 1024
            _check(payload)


if __name__ == "__main__":
    main()
