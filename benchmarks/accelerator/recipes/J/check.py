"""Check immutable proof records, live versions and rank order."""

from re import fullmatch

import example
from speedups.accelerator import Accelerator


def hand_case():
    # Two large prints fit per sheet. Twenty sheets take 6 + 1 + 2 minutes.
    small = (210, 297, 40, 1, False)
    # 101 sheets, 202 faces, two stacks, front film. Total 6 + 11 + 4 + 15.
    large = (210, 297, 201, 2, True)
    # Rotation fits 21 cards per sheet. Total 6 + 2 + 2 + 6 minutes.
    cards = (90, 55, 420, 2, True)
    opening = ((0, "P1", 1, 50, small), (1, "P2", 3, 50, small),
               (2, "P3", 2, 80, large))
    frames = (
        (),
        ((1, "P2", 4, 50, small), (0, "P1", 2, 50, small)),
        ((2, "P3", 3, 20, large),),
        ((1, "P2", 5, 50, large),),
        ((2, "P4", 1, 57, cards),),
        ((0, "P1", 3, 61, small),),
        ((2, "P4", 2, 30, cards),),
        (),
    )
    expected = (
        ((0, "P1", 1, 41), (1, "P2", 3, 41)),
        ((0, "P1", 2, 41), (1, "P2", 4, 41)),
        ((2, "P3", 3, -16), (0, "P1", 2, 41)),
        ((2, "P3", 3, -16), (1, "P2", 5, 14)),
        ((1, "P2", 5, 14), (0, "P1", 2, 41)),
        ((1, "P2", 5, 14), (2, "P4", 1, 41)),
        ((1, "P2", 5, 14), (2, "P4", 2, 14)),
        ((1, "P2", 5, 14), (2, "P4", 2, 14)),
    )
    return ((2, opening), frames), expected


def check_input(payload):
    setup, frames = payload
    k, opening = setup
    assert all(type(part) is tuple for part in (payload, setup, opening, frames))
    assert type(k) is int and 1 <= k <= len(opening)
    assert 8 <= len(frames) <= 32
    assert all(row[0] == i for i, row in enumerate(opening))
    assert len(repr(payload).encode()) < 250 * 1024
    for batch in (opening, *frames):
        assert type(batch) is tuple
        assert len({row[0] for row in batch}) == len(batch)
        for row in batch:
            assert type(row) is tuple and tuple(map(type, row)) == (int, str, int, int, tuple)
            assert 0 <= row[0] < len(opening) and row[2] > 0
            assert tuple(map(type, row[4])) == (int, int, int, int, bool)
            w, h, copies, faces, _ = row[4]
            assert w > 0 and h > 0 and copies > 0 and faces in (1, 2)
            assert max(w, h) + 6 <= 440 and min(w, h) + 6 <= 310


def check_reply(payload, reply):
    (k, opening), frames = payload
    assert type(reply) is tuple and len(reply) == len(frames)
    assert len(repr(reply).encode()) < 1024 * 1024
    board = list(opening)
    for edits, slips in zip(frames, reply):
        for row in edits:
            board[row[0]] = row
        assert type(slips) is tuple and len(slips) == k
        assert len({slip[0] for slip in slips}) == k
        assert list(slips) == sorted(slips, key=lambda slip: (slip[3], slip[0]))
        for slip in slips:
            assert type(slip) is tuple and tuple(map(type, slip)) == (int, str, int, int)
            assert slip[:3] == board[slip[0]][:3]


def compare(payload, engines, expected=None):
    check_input(payload)
    snapshot = repr(payload)
    reference = example.direct(payload)
    check_reply(payload, reference)
    if expected is not None:
        assert reference == expected
    for engine in engines:
        answer = example.integrated(engine, payload)
        check_reply(payload, answer)
        assert answer == reference
    assert repr(payload) == snapshot


def check():
    assert fullmatch(r"[A-Za-z0-9 -]{1,70}", example.label())
    engines = (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
               Accelerator(strategy="reuse", capacity=3, verify=True),
               Accelerator(strategy="reuse", verify=True))
    payload, expected = hand_case()
    compare(payload, engines, expected)
    previous = None
    for seed in (1, 2):
        streams = example.inputs(seed)
        assert type(streams) is dict and tuple(streams) == ("local", "turnover")
        assert streams == example.inputs(seed)
        assert streams["local"] != streams["turnover"]
        for name, payload in streams.items():
            assert previous is None or previous[name] != payload
            assert 500 <= sum(map(len, payload[1])) <= 5000
            compare(payload, engines)
        previous = streams


if __name__ == "__main__":
    check()
