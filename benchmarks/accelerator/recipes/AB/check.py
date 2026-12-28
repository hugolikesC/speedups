"""Check the rehearsal list by hand and under each requested engine setting."""

import example
from speedups.accelerator import Accelerator


def check_input(value):
    if type(value) is tuple:
        for child in value:
            check_input(child)
    else:
        assert type(value) is int


def check_output(answer, count, size, k):
    assert type(answer) is tuple and len(answer) == count
    assert len(repr(answer).encode()) < 1024 * 1024
    for frame in answer:
        assert type(frame) is tuple and len(frame) == k
        for row in frame:
            assert type(row) is tuple and len(row) == 2
            assert type(row[0]) is int and type(row[1]) is int
            assert 0 <= row[0] < size
        assert len({i for i, _ in frame}) == k
        assert list(frame) == sorted(frame, key=lambda row: (-row[1], row[0]))


def compare(payload, expected=None):
    (_, _, cues, k), frames = payload
    check_input(payload)
    assert 8 <= len(frames) <= 32
    assert len(repr(payload).encode()) < 250 * 1024
    reference = example.direct(payload)
    check_output(reference, len(frames), len(cues), k)
    if expected is not None:
        assert reference == expected
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        answer = example.integrated(engine, payload)
        check_output(answer, len(frames), len(cues), k)
        assert answer == reference


def hand():
    pieces = ((10, 15), (15, 10), (20, 15), (5, 5))
    plans = ((0, 1, 2, 3), (1, 0, 3, 2), (0, 1, 3, 2))
    cues = ((0, 20), (1, 25), (2, 15), (0, 15), (1, 20), (2, 20))
    reset = tuple(enumerate(pieces))
    deck = ((0, (25, 5)), (1, (10, 20)))
    reports = ((), ((2, (15, 15)),), ((2, (10, 15)),), deck, deck,
               ((3, (40, 5)),), reset, ((2, (20, 30)),))

    # The three plan durations start at 25, 30 and 20 seconds. The first
    # cut brings plan zero to 20. The second cut leaves it at the deck limit.
    first = ((3, 10), (4, 10), (0, 5))
    cut = ((4, 10), (1, 5), (2, 5))
    slower = ((2, 30), (3, 30), (0, 25))
    expected = (first, cut, cut, slower, slower,
                ((2, 40), (4, 35), (5, 35)), first, ((2, 20), (4, 15), (5, 15)))
    for k in (1, 3):
        compare(((pieces, plans, cues, k), reports),
                tuple(frame[:k] for frame in expected))
    compare(((pieces, plans, cues, len(cues)), reports))


def main():
    name = example.label()
    assert type(name) is str and 1 <= len(name) <= 70 and name.isascii()
    assert all(c.isalnum() or c in " -" for c in name)
    hand()
    seen = []
    for seed in (1, 2):
        cases = example.inputs(seed)
        assert type(cases) is dict and tuple(cases) == ("local", "turnover")
        assert cases == example.inputs(seed)
        for payload in cases.values():
            assert payload not in seen
            seen.append(payload)
            compare(payload)


if __name__ == "__main__":
    main()
