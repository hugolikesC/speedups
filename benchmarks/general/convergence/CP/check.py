"""Replay the supplied transitions and check record semantics independently."""

from itertools import product
from random import Random

from workload import cases, special


def record_update(event, state):
    uses, flags = divmod(state, 16)
    missing, flags = divmod(flags, 8)
    held, stage = divmod(flags, 4)
    if event == 0:
        uses, stage, held = min(uses + 1, 15), 1, 0
    elif event == 1:
        stage = 0
    elif event == 2:
        if stage:
            stage = min(3, stage + 1)
    elif event == 3:
        held = 1
    elif event == 4:
        held = 0
    elif event == 5:
        missing = 1
    else:
        uses, missing = 0, 0
    return 16 * uses + 8 * missing + 4 * held + stage


def replay(table, histories):
    answers = []
    for state, events in histories:
        for event in events:
            state = table[event][state]
        answers.append(state)
    return tuple(answers)


def verify(name, table, histories):
    expected = replay(table, histories)
    result = special(name, table, histories)
    assert type(result) is tuple and all(type(s) is int for s in result)
    assert result == expected
    return result, expected


def generated(seed):
    jobs = cases(seed)
    assert type(jobs) is dict and len(jobs) == 1
    name, = jobs
    assert type(name) is str and name == "rental-kit-lending-records"
    assert type(jobs[name]) is tuple
    table, histories = jobs[name]
    assert type(table) is tuple and len(table) == 7
    for event, outputs in enumerate(table):
        assert type(outputs) is bytes and len(outputs) == 256
        assert len(set(outputs)) > 1
        for state, value in enumerate(outputs):
            assert value == record_update(event, state)
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    for pair in histories:
        assert type(pair) is tuple
        initial, events = pair
        assert type(initial) is int and 0 <= initial < 256
        assert type(events) is bytes and len(events) <= 65536
        assert all(e < len(table) for e in events)
    total = sum(len(events) for _, events in histories)
    assert 32768 <= total <= 262144
    saved = verify(name, table, histories)
    verify(name, table, histories[::-1])
    assert jobs == cases(seed)
    print("Seed", seed, "histories", len(histories), "event bytes", total)
    return name, table, histories, saved


def main():
    name, table, first, saved1 = generated(1)
    name2, table2, second, saved2 = generated(2)
    assert (name, table) == (name2, table2) and first != second
    verify(name, table, ())
    verify(name, table, tuple((s, b"") for s in range(256)))
    verify(name, table, tuple((s, bytes((e,))) for s in range(256) for e in range(7)))
    for s in (0, 2, 13, 255):
        verify(name, table, tuple((s, bytes(seq)) for seq in product(range(7), repeat=3)))
    verify(name, table, ((0, bytes((3, 0, 2, 3, 5, 1))),
                         (255, bytes((6, 4, 1))), (0, bytes((0, 2, 2)) * 256),
                         (1, bytes((2,)) * 256), (7, bytes((4, 3, 4, 5, 6)))))
    assert special(name, table, ((0, bytes((3, 0, 2, 3, 5, 1))),)) == (28,)
    for seed in (1, 2):
        draw = Random(seed).random
        arbitrary = tuple((s, bytes(int(draw() * 7) for _ in range(s % 31)))
                          for s in range(256))
        verify(name, table, arbitrary)
    assert saved1[0] == saved1[1] and saved2[0] == saved2[1]
    print("All record rules, chronological replays and saved answers passed.")


if __name__ == "__main__":
    main()
