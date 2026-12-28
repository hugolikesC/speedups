"""Exercise the complete desk reports against hand and direct results."""

from collections import Counter
import re

import example
from speedups.accelerator import Accelerator


def hand():
    # Opening finishes are 12, 12, 16 and 12. Moving fixture 2 to
    # court 0 makes its latest team ready at 24. With warmup it needs
    # minute 27, so its posted tip at 20 must move by ten minutes.
    setup = ((0, 0, 1, 1),
             ((0, 1, 0), (0, 0, 1), (0, 2, 2), (0, 3, 2)),
             ((0, 1, 0, 20), (0, 1, 1, 20), (2, 3, 2, 20), (2, 3, 3, 20)))
    frames = (
        ((), ()),
        ((), ((0, 2, 20), (2, 0, 20))),
        (((2, 3, 2),), ()),
        (((0, 1, 1),), ()),
        (((3, 3, 3),), ()),
        ((), ((0, 2, 30), (2, 0, 30))),
        (((0, 2, 1), (3, 4, 3)), ()),
        ((), ((0, 2, 20),)),
    )
    expected = (
        ((2, 5), (3, 5)),
        ((2, 10), (0, 5), (3, 5)),
        ((0, 5), (2, 5)),
        ((0, 10), (1, 5), (2, 5)),
        ((0, 10), (2, 10), (1, 5)),
        ((1, 5), (3, 5)),
        (),
        ((0, 5),),
    )
    return (setup, frames), expected


def immutable(value):
    if type(value) is tuple:
        for member in value:
            immutable(member)
    else:
        assert type(value) is int


def check_input(payload, generated):
    immutable(payload)
    assert len(repr(payload).encode()) < 2 * 1024 * 1024
    (halls, opening, fixtures), frames = payload
    n = len(halls)
    assert len(opening) == len(fixtures) == n >= 3
    assert 8 <= len(frames) <= 32
    if generated:
        assert 500 <= n * len(frames) <= 5000
    assert Counter(x for a, b, _, _ in fixtures for x in (a, b)) == dict.fromkeys(range(n), 2)
    assert all(a != b and t % 5 == 0 for a, b, c, t in fixtures)
    courts = [c for _, _, c, _ in fixtures]
    assert sorted(courts) == list(range(n))
    tips = [t for _, _, _, t in fixtures]
    seen_scores = moved = rescheduled = False
    for scores, moves in frames:
        assert len({c for c, _, _ in scores}) == len(scores)
        assert len({i for i, _, _ in moves}) == len(moves)
        for c, a, b in scores:
            assert 0 <= c < n and min(a, b) >= 0
            seen_scores = True
        for i, court, tip in moves:
            assert 0 <= i < n and 0 <= court < n and tip % 5 == 0
            moved |= halls[courts[i]] != halls[court]
            rescheduled |= tips[i] != tip
            courts[i], tips[i] = court, tip
        assert sorted(courts) == list(range(n))
    assert seen_scores and moved and rescheduled


def check_reports(reports, payload):
    immutable(reports)
    assert len(repr(reports).encode()) < 1024 * 1024
    assert len(reports) == len(payload[1])
    for report in reports:
        assert len(report) <= 3 and len({i for i, _ in report}) == len(report)
        assert tuple(sorted(report, key=lambda row: (-row[1], row[0]))) == report
        for i, minutes in report:
            assert 0 <= i < len(payload[0][2]) and minutes > 0 and minutes % 5 == 0


def compare(payload, expected=None):
    check_input(payload, expected is None)
    direct = example.direct(payload)
    check_reports(direct, payload)
    if expected is not None:
        assert direct == expected
    for engine in (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        actual = example.integrated(engine, payload)
        check_reports(actual, payload)
        assert actual == direct


def main():
    name = example.label()
    assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,70}", name)
    compare(*hand())
    previous = None
    for seed in (1, 2):
        streams = example.inputs(seed)
        assert type(streams) is dict and tuple(streams) == ("local", "turnover")
        assert streams == example.inputs(seed)
        assert streams["local"] != streams["turnover"]
        for label, payload in streams.items():
            if previous is not None:
                assert previous[label] != payload
            compare(payload)
        previous = streams


if __name__ == "__main__":
    main()
