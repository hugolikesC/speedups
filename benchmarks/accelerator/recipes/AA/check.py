"""Hand calculations and whole-stream equivalence for the rehearsal planner."""

import re

import example
from speedups.accelerator import Accelerator


def integers_and_tuples(value):
    if type(value) is tuple:
        for item in value:
            integers_and_tuples(item)
    else:
        assert type(value) is int


def compare(payload, expected=None):
    integers_and_tuples(payload)
    snapshot = repr(payload)
    assert len(snapshot.encode()) < 2 * 1024**2
    _, frames = payload
    answer = example.direct(payload)
    integers_and_tuples(answer)
    assert type(answer) is tuple and len(answer) == len(frames)
    assert len(repr(answer).encode()) < 1024**2
    assert repr(payload) == snapshot
    if expected is not None:
        assert answer == expected, (answer, expected)
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        result = example.integrated(engine, payload)
        integers_and_tuples(result)
        assert result == answer
        assert repr(payload) == snapshot


def hand_case():
    wagons = ((0, 6, 14, 2), (1, 9, 9, 1), (0, 3, 12, 2))
    cues = ((0, 1, 16, 18), (1, 2, 8, 16), (2, 0, 26, 20), (1, 0, 14, 24))
    frames = (
        ((), (), (1, 0, 2, 3)),
        (((1, 0, 0),), (), (1, 0, 2, 3)),
        (((1, 2, 24),), ((2, 31),), (0, 1, 2, 3)),
        (((1, 1, 20),), (), (3, 2, 1, 0)),
        (((0, 0, 1),), (), (3, 1, 2, 0)),
        ((), ((0, 70), (1, 70), (2, 70), (3, 70)), (2, 0, 1)),
    )
    # Initially moves take 8, 10 and 5 seconds. Cue 2 waits for the fade.
    # Switching wings on wagon 1 preserves its time, then changes which
    # measurement matters. Cues with equal loop counts follow sheet order.
    expected = (
        ((2, -6), (1, 1)),
        ((2, -6), (1, 1)),
        ((0, 0), (1, 1)),
        ((3, -5), (1, -10)),
        ((3, -13), (0, -19)),
        (),
    )
    compare(((wagons, cues, 2), frames), expected)


def main():
    assert re.fullmatch(r"[A-Za-z0-9 -]{1,70}", example.label())
    hand_case()
    previous = []
    for seed in (1, 2):
        cases = example.inputs(seed)
        assert type(cases) is dict and tuple(cases) == ("local", "turnover")
        assert cases == example.inputs(seed)
        for payload in cases.values():
            assert payload not in previous
            previous.append(payload)
            _, frames = payload
            assert 8 <= len(frames) <= 32
            assert 500 <= sum(len(order) for _, _, order in frames) <= 5000
            compare(payload)


if __name__ == "__main__":
    main()
