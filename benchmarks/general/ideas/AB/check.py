"""Exhaustive small selections and adversarial admission sequences."""

from itertools import product

from experiment import Selector


def verify(engine, keys, target):
    order = []

    def visit(i):
        order.append(i)
        return None if len(order) % 2 else (i, len(order))

    expected = [i for i in range(len(keys)) if keys[i] == target]
    result = engine.select(keys, target, visit)
    assert order == expected
    assert result == [None if j % 2 else (i, j) for j, i in enumerate(expected, 1)]
    assert len(engine.recent) <= engine.RECENT and len(engine.active) <= engine.ACTIVE
    assert engine.recent.keys().isdisjoint(engine.active)
    positions = sum(len(e.inside or ()) for e in engine.active.values())
    assert positions == engine.live <= engine.ACTIVE * engine.cap
    return result


def small():
    engine = Selector()
    total = 0
    for n in range(6):
        for keys in product(range(3), repeat=n):
            for target in (0, 1, 2, 3) * 3:
                verify(engine, keys, target)
                total += 1
    return total


def thresholds():
    count = 0
    for k in (1, 2, 15, 16, 17):
        for delta in (-1, 0, 1):
            width = 3 * k + 8 + delta
            engine = Selector()
            keys = (1,) * (k + 1) + (0,) * (width - k) + (1,)
            for _ in range(3):
                verify(engine, keys, 1)
            buy = k <= 16 and delta >= 0
            assert engine.live == (k if buy else 0)
            assert engine.events["inside_tests"] == width * (1 if buy else 2)
            assert engine.events["build"] == int(buy)
            count += 1
    return count


def replacement():
    engine = Selector()
    labels = tuple(7 + i * (2**61 - 1) for i in range(7))
    keys = labels * 18
    for label in labels[:4]:
        verify(engine, keys, label)
        verify(engine, keys, label)
    assert engine.live == 64
    for target in range(20, 40):
        verify(engine, keys, target)
    saved = verify(engine, keys, labels[0])
    expected = saved[:]
    verify(engine, keys, labels[4])
    verify(engine, keys, labels[4])
    assert labels[1] not in engine.active and labels[0] in engine.active
    assert engine.live == 64 and engine.events["freed"] == 16
    for column in (keys[1:] + keys[:1], tuple(list(keys)), keys):
        for _ in range(3):
            verify(engine, column, labels[0])
    engine.clear()
    assert engine.column is None and engine.live == 0
    assert engine.events["written"] == engine.events["freed"]
    del engine
    assert saved == expected


if __name__ == "__main__":
    print(small(), "exhaustive requests")
    print(thresholds(), "boundary triples")
    replacement()
    print("capacity, replacement, relabeling and saved answers passed")
