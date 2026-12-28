"""Small independent oracle, exhaustive short queues and longer stress cases."""

from functools import reduce
from itertools import product
from random import Random

from experiment import direct, shared, examples


def verify(initial, events, start, step):
    # Recreate each observed input by slicing immutable tuples, then fold anew.
    expected = []
    snapshot = initial
    for event in events:
        if type(event) is int:
            expected.append(reduce(step, snapshot[:event], start))
        else:
            i, value = event
            snapshot = snapshot[:i] + (value,) + snapshot[i + 1:]
    answers, base = direct(initial, events, start, step)
    assert answers == expected
    assert base.calls == sum(e for e in events if type(e) is int)
    for policy in ("prefix", "repair", "guard"):
        answers, work = shared(initial, events, start, step, policy)
        assert answers == expected, (initial, events, policy)
        if policy == "prefix":
            plain = work.calls
        assert work.calls + work.credit <= plain <= base.calls
        assert work.equal + work.stores == work.calls
        if policy == "guard":
            assert work.upkeep() <= 32 + 4 * work.credit + 3 * len(initial) + 3


def reset_or_advance(state, token):
    return (state + 1) % 5 if token else 0


def main():
    for _, data, events, start, step in examples():
        verify(data, events, start, step)
    verify((), (), 0, reset_or_advance)
    verify((), (0, 0), 0, reset_or_advance)
    # Early rejoin, later pending edit, cutoff exactly at the dirty edge.
    verify((1, 0, 1, 1), (4, (0, 0), (3, 0), 1, 3, 4, (3, 1), 4),
           0, reset_or_advance)
    # Keep an edit pending past many short reads until the guard switches.
    verify((1,) * 64, (64, (63, 0)) + (63,) * 40 + (64, 63), 0, reset_or_advance)

    alphabet = (0, 1, 2, (0, 0), (0, 1), (1, 0), (1, 1))
    for events in product(alphabet, repeat=5):
        verify((1, 0), events, 0, reset_or_advance)
    for seed in (1, 2):
        rng = Random(seed)
        for n in (1, 3, 12, 31, 64):
            for _ in range(16):
                data = tuple(int(rng.random() < 0.7) for _ in range(n))
                events = []
                for _ in range(96):
                    if rng.random() < 0.5:
                        events.append(int((n + 1) * rng.random()))
                    else:
                        events.append((int(n * rng.random()), int(2 * rng.random())))
                verify(data, events, 0, reset_or_advance)
    print("checks passed")


if __name__ == "__main__":
    main()
