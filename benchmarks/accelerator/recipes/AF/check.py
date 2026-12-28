"""Hand calculation and generated rehearsal schedule checks."""

import example
from speedups.accelerator import Accelerator


def check_answer(answer, expected, k, n):
    assert type(answer) is tuple and answer == expected
    assert len(repr(answer).encode()) < 1024 * 1024
    for row in answer:
        assert type(row) is tuple and len(row) == len(set(row)) == k
        assert all(type(i) is int and 0 <= i < n for i in row)


def compare(payload, hand=None):
    (k, _), frames = payload
    n = len(frames[0])
    before = repr(payload)
    baseline = example.direct(payload)
    assert len(baseline) == len(frames)
    expected = baseline if hand is None else hand
    check_answer(baseline, expected, k, n)
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        result = example.integrated(engine, payload)
        check_answer(result, expected, k, n)
    assert repr(payload) == before


def hand_check():
    sheets = (
        ((0, 0, 10), (1, 0, 6), (1, 1, 4), (0, 0, 3)),
        ((1, 0, 4), (1, 0, 7), (2, 2, 5)),
        ((0, 0, 6), (2, 0, 9)),
    )
    # The three sheets take 14, 16 and 9 seconds. Four slots tie at +4.
    frames = (
        ((0, 10, 0), (1, 12, 1), (2, 10, 0), (3, 5, 2), (4, 20, 0)),
        ((3, 3, 2), (0, 19, 1)),
        (),
        ((4, 18, 1), (2, 20, 0), (1, 20, 1), (3, 15, 2)),
        ((3, 12, 0), (1, 12, 0), (2, 12, 0), (0, 12, 0), (4, 12, 0)),
    )
    # The fourth frame has negative scores throughout, then all slots tie.
    answers = ((0, 1, 2), (3, 1, 2), (3, 1, 2), (4, 0, 1), (0, 1, 2))
    compare(((3, sheets), frames), answers)


def immutable(value):
    if type(value) is tuple:
        return all(immutable(v) for v in value)
    return type(value) is int


def main():
    hand_check()
    title = example.label()
    assert type(title) is str and title.isascii() and 1 <= len(title) <= 70
    assert all(c.isalnum() or c in " -" for c in title)
    seen = set()
    for seed in (1, 2):
        cases = example.inputs(seed)
        assert tuple(cases) == ("local", "turnover")
        assert example.inputs(seed) == cases
        for payload in cases.values():
            assert immutable(payload) and payload not in seen
            seen.add(payload)
            assert len(repr(payload).encode()) < 250 * 1024
            (k, sheets), frames = payload
            n = len(frames[0])
            assert 1 <= k <= n and 8 <= len(frames) <= 32
            assert tuple(row[0] for row in frames[0]) == tuple(range(n))
            assert 500 <= sum(map(len, frames)) <= 5000
            for rows in frames:
                assert len(rows) == len({row[0] for row in rows})
                assert all(0 <= i < n and window >= 0 and 0 <= sheet < len(sheets)
                           for i, window, sheet in rows)
            compare(payload)


if __name__ == "__main__":
    main()
