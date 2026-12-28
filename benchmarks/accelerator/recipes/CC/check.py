"""Independent examples and whole-stream checks of the league board."""

from re import fullmatch

import example
from speedups.accelerator import Accelerator


def _verify_types(value, leaves):
    if type(value) is tuple:
        for child in value:
            _verify_types(child, leaves)
    else:
        assert type(value) in leaves


def _compare(payload, expected):
    engines = (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
               Accelerator(strategy="reuse", capacity=3, verify=True))
    for engine in engines:
        answer = example.integrated(engine, payload)
        _verify_types(answer, (bytes,))
        assert answer == expected


def _hand():
    clubs = (b"Ember", b"Lake", b"Moss", b"Owl")
    draw = ((b"Lake", b"Moss", (600, b"Blue")), (b"Owl", b"Ember", (660, b"Red")))
    board = b"Moss.Lake/Moss\xffOwl 7Ember Lake_x owl"
    frames = (
        (board, ()),
        (board, (("slot0", (625, b"Annex")), ("score1", (2, 0)))),
        (b"Ember!Ember 9Lake Moss_Moss Moss", (("score0", (1, 1)),)),
        (b"", (("slot1", (705, b"West")), ("score1", None))),
    )
    payload = (clubs, 3, draw), frames
    blue = b"Lake v Moss | 10:00 | Blue"
    red = b"Owl v Ember | 11:00 | Red"
    annex = b"Lake v Moss | 10:25 | Annex"
    win = b"Owl 2-0 Ember (final)"
    tie = b"Lake 1-1 Moss (final)"
    west = b"Owl v Ember | 11:45 | West"
    expected = (
        ((b"Moss", blue), (b"Lake", blue), (b"Owl", red)),
        ((b"Moss", annex), (b"Lake", annex), (b"Owl", win)),
        ((b"Ember", win), (b"Moss", tie), (b"Lake", tie)),
        ((b"Ember", west), (b"Lake", tie), (b"Moss", tie)),
    )
    assert example.direct(payload) == expected
    _compare(payload, expected)


def _streams():
    assert fullmatch(r"[A-Za-z0-9 -]{1,70}", example.label())
    seen = set()
    for seed in (1, 2):
        data = example.inputs(seed)
        assert tuple(data) == ("local", "turnover")
        assert data == example.inputs(seed)
        for payload in data.values():
            _verify_types(payload, (bytes, str, int, bool, type(None)))
            assert payload not in seen
            seen.add(payload)
            assert len(repr(payload).encode()) < 250 * 1024
            (clubs, k, draw), frames = payload
            assert 8 <= len(frames) <= 32
            assert 40 * 1024 <= sum(len(board) for board, _ in frames) <= 300 * 1024
            assert sorted(clubs) == sorted(side for home, away, _ in draw for side in (home, away))
            assert len(set(clubs)) == len(clubs)
            expected = example.direct(payload)
            _verify_types(expected, (bytes,))
            assert len(repr(expected).encode()) < 1024 * 1024
            assert len(expected) == len(frames)
            for reply in expected:
                assert len(reply) == len({club for club, card in reply}) == k
            assert len({tuple(club for club, card in row) for row in expected}) > 1
            _compare(payload, expected)
        assert data == example.inputs(seed)


if __name__ == "__main__":
    _hand()
    _streams()
