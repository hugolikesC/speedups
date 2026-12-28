"""Exercise full standings snapshots with each public configuration."""

import example
from speedups.accelerator import Accelerator


def check_payload(value):
    if type(value) is tuple:
        for element in value:
            check_payload(element)
    else:
        assert type(value) in (int, bool, str, bytes, type(None))


def check_reply(reply, n, k, size):
    assert type(reply) is tuple and len(reply) == size
    assert len(repr(reply).encode()) < 1024 * 1024
    for row in reply:
        assert type(row) is tuple and len(row) == k
        for pair in row:
            assert type(pair) is tuple and len(pair) == 2
            team, points = pair
            assert type(team) is int and 0 <= team < n
            assert type(points) is int and points >= 0
        assert len({team for team, _ in row}) == k
        assert row == tuple(sorted(row, key=lambda pair: (-pair[1], pair[0])))


def compare(payload, expected=None):
    check_payload(payload)
    original = repr(payload)
    assert len(original.encode()) < 2 * 1024 * 1024
    setup, frames = payload
    assert 8 <= len(frames) <= 32
    n, k = setup[:2]
    baseline = example.direct(payload)
    check_reply(baseline, n, k, len(frames))
    assert expected is None or expected == baseline
    for engine in (
        Accelerator(),
        Accelerator(verify=True),
        Accelerator(strategy="direct"),
        Accelerator(strategy="reuse", capacity=3, verify=True),
    ):
        answer = example.integrated(engine, payload)
        check_reply(answer, n, k, len(frames))
        assert answer == baseline and repr(payload) == original
    return baseline


def hand_check():
    history = ((8, 9, 2, 0), (1, 0, 1, 1), (2, 3, 0, 0),
               (4, 5, 0, 1), (6, 7, 0, 0))
    games = ((0, 0, 0, 1), (0, 0, 2, 3), (0, 1, 0, 2), (0, 1, 1, 3),
             (1, 0, 4, 5), (1, 0, 6, 7), (1, 1, 4, 6), (1, 1, 5, 7))
    scores = ((2, 0), (1, 1), (0, 3), (4, 0),
              (2, 0), (0, 1), (None, None), (0, 0))
    setup = (10, 4, history, (1, 3), ((0, 1), (1, 2)), games, scores)
    frames = (
        ((), (), ()),
        (((0, 2),), (), ((5, 1, 1),)),
        ((), ((0, 1, 3), (1, 0, 3)), ((0, 0, 2), (6, 1, 0))),
        ((), ((1, 0, 1),), ()),
        ((), (), ((6, None, None),)),
        ((), ((1, 0, 1),), ((6, None, None),)),
        (((1, 4),), (), ()),
        ((), (), ((0, 0, 3),)),
    )
    # Team 8 has no pending game. Its three points enter at the venue swap.
    expected = (
        ((7, 5), (0, 4), (5, 4), (4, 3)),
        ((2, 5), (0, 4), (1, 4), (5, 4)),
        ((1, 4), (5, 3), (8, 3), (2, 2)),
        ((4, 6), (1, 4), (5, 4), (7, 3)),
        ((1, 4), (5, 4), (4, 3), (7, 3)),
        ((1, 4), (5, 4), (4, 3), (7, 3)),
        ((1, 7), (2, 5), (5, 4), (4, 3)),
        ((1, 7), (2, 5), (5, 4), (4, 3)),
    )
    compare((setup, frames), expected)


def main():
    label = example.label()
    assert type(label) is str and 1 <= len(label) <= 70 and label.isascii()
    assert all(c.isalnum() or c in " -" for c in label)
    hand_check()
    seen = set()
    for seed in (1, 2):
        jobs = example.inputs(seed)
        assert type(jobs) is dict and tuple(jobs) == ("local", "turnover")
        assert jobs == example.inputs(seed)
        for payload in jobs.values():
            assert payload not in seen
            seen.add(payload)
            result = compare(payload)
            assert len(set(result)) > 1
            assert any(len({value for _, value in row}) < len(row) for row in result)


if __name__ == "__main__":
    main()
