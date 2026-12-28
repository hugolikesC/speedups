"""Compare the full staging board replies across public accelerator modes."""

import re

import example
from speedups.accelerator import Accelerator


def _tree(value):
    if type(value) is tuple:
        for child in value:
            _tree(child)
    else:
        assert type(value) is int


def _board(payload):
    _tree(payload)
    assert len(repr(payload).encode("ascii")) < 2 * 1024 * 1024
    initial, frames = payload
    assert len(initial) >= 4 and 8 <= len(frames) <= 32
    count = len(initial) + sum(map(len, frames))
    assert 500 <= count <= 5000
    for rows in (initial,) + frames:
        positions = set()
        for pos, station, start, bins in rows:
            assert pos not in positions and 0 <= pos < len(initial)
            positions.add(pos)
            assert 0 <= station < 12 and start >= 0
            assert bins and len({(a, b) for a, b, _ in bins}) == len(bins)
            assert all(a > 0 and b > 0 and units > 0 for a, b, units in bins)


def _answer(payload, reply):
    _tree(reply)
    assert len(repr(reply).encode("ascii")) < 1024 * 1024
    assert len(reply) == len(payload[1])
    for cards in reply:
        assert len(cards) == len({pos for pos, _ in cards}) == 4
        assert all(0 <= pos < len(payload[0]) for pos, _ in cards)
        assert tuple(sorted(cards, key=lambda pair: (pair[1], pair[0]))) == cards


def _compare(payload, hand=None):
    snapshot = repr(payload)
    expected = example.direct(payload)
    _answer(payload, expected)
    if hand is not None:
        assert expected == hand, (expected, hand)
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        actual = example.integrated(engine, payload)
        _answer(payload, actual)
        assert actual == expected, (actual, expected)
        assert repr(payload) == snapshot


def _hand():
    # Walking plus handling takes 41, 116 and 170 seconds respectively.
    # In b the two bins share a single aisle trip.
    a = ((1, 1, 1),)
    b = ((2, 4, 3), (2, 5, 3))
    c = ((1, 4, 5), (3, 6, 3))
    initial = ((0, 0, 10, a), (1, 1, 10, a), (2, 3, 11, b),
               (3, 6, 15, c), (4, 9, 14, c), (5, 7, 20, a))
    frames = (
        (),
        ((5, 7, 10, a), (0, 0, 15, b)),
        ((3, 6, 14, a), (4, 9, 5, c)),
        ((4, 9, 14, c), (2, 3, 10, a), (5, 7, 20, a)),
        (),
        ((1, 1, 10, c), (0, 0, 9, b)),
        ((0, 0, 10, c),),
        ((0, 0, 14, b), (1, 1, 16, c), (2, 3, 16, a)),
    )
    answers = (
        ((2, 5), (0, 6), (1, 6), (3, 6)),
        ((5, 3), (2, 5), (1, 6), (3, 6)),
        ((4, -3), (5, 3), (2, 5), (1, 6)),
        ((2, 5), (1, 6), (4, 6), (3, 7)),
        ((2, 5), (1, 6), (4, 6), (3, 7)),
        ((0, 4), (1, 4), (2, 5), (4, 6)),
        ((0, 4), (1, 4), (2, 5), (4, 6)),
        ((4, 6), (3, 7), (0, 9), (1, 10)),
    )
    _compare((initial, frames), answers)


def main():
    name = example.label()
    assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,70}", name)
    _hand()
    previous = None
    for seed in (1, 2):
        cases = example.inputs(seed)
        assert type(cases) is dict and tuple(cases) == ("local", "turnover")
        assert cases == example.inputs(seed) and cases["local"] != cases["turnover"]
        for kind, payload in cases.items():
            if previous is not None:
                assert payload[0] != previous[kind][0] and payload[1] != previous[kind][1]
            _board(payload)
            _compare(payload)
        previous = cases


if __name__ == "__main__":
    main()
