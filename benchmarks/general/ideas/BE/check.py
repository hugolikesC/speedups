"""Adversarial and enumerated tests of complete outputs, state and accounting."""

from collections import Counter
from itertools import product

from experiment import Replay, direct, examples, reserve, running


def compare(engine, initial, seq):
    c = Counter()
    expected = direct(engine.step, initial, seq, Counter())
    actual = engine.run(initial, seq, c)
    assert actual == expected
    b = engine.block
    attempts = c['store'] + c['overflow']
    assert c['steps'] + b * c['hits'] == c['items'] == len(seq)
    assert c['steps'] == b * attempts + c['gap'] + c['tail']
    assert c['hits'] + c['stale'] <= c['tests'] <= 4 * (attempts + c['hits'])
    assert c['tests'] <= c['probes'] <= len(seq)
    assert attempts == c['slices'] + c['stale']
    assert len(engine.table) <= engine.capacity
    for span, need, put, reply in engine.table.values():
        assert len(span) == len(reply) == b
        if not engine.whole:
            assert len(need) + len(put) <= engine.budget
    return c


def machine(p, op):
    if op == 0:
        p.write(0, 0)
    elif op == 1:
        p.write(0, p.read(0) + 1)
    else:
        x = p.read(0)
        p.write(0, 2 * x + p.read(1 if x % 2 else 2))
    return p.read(0)


def targeted():
    # The gap changes the carry. A pre-gap check would accept a stale block.
    e = Replay(running, block=4)
    block = (1, 2, 3, 4)
    compare(e, (0,), block)
    c = compare(e, (0,), (7,) + block)
    assert c['gap'] == c['stale'] == 1 and not c['hits']
    assert compare(e, (7,), block)['hits'] == 1

    # Same-value writes still have to be replayed. Guard only read-before-write.
    e = Replay(machine, block=3, budget=1)
    compare(e, (0, 1, 2), (0, 0, 0))
    assert compare(e, (7, 8, 9), (0,) * 6)['hits'] == 2

    # Unread fallback stock may change. Once needed, it must be validated.
    e = Replay(reserve, block=2)
    compare(e, (8, 1), (3, 3))
    assert compare(e, (8, 9), (3, 3))['hits'] == 1
    assert compare(e, (2, 9), (3, 3))['stale'] == 1
    assert compare(e, (2, 4), (3, 3))['stale'] == 1

    # Same anchor and multiset, different noncommuting interior operations.
    e = Replay(machine, block=6, capacity=1)
    old = e.run((0, 1, 2), (0, 0, 1, 1, 2, 0), Counter())
    c = compare(e, (0, 1, 2), (0, 1, 0, 1, 2, 0))
    assert c['tests'] == c['replace'] == 1 and not c['hits']
    assert compare(e, (0, 1, 2), (1,) * 6)['evict'] == 1
    del e
    assert old == ((0, 0, 1, 2, 6, 0), (0, 1, 2))

    e = Replay(running, block=2, budget=1)
    c = compare(e, (0,), tuple(range(24)))
    assert c['overflow'] == 4 and c['tail'] == 16 and not e.table


def main():
    targeted()
    for b in (1, 3, 5):
        e = Replay(machine, block=b, capacity=3, budget=4)
        for seq in product(range(3), repeat=5):
            compare(e, (0, 1, 3), seq)
            compare(e, (1, 1, 3), (0,) + seq)
            compare(e, (0, 4, 3), seq[::-1] + seq)
        compare(e, (1, 2, 3), ())

    for name, step, initial, streams in examples():
        e = Replay(step)
        totals = Counter()
        for seq in streams:
            totals.update(compare(e, initial, seq))
        if name in ('fresh', 'aliases', 'carry'):
            assert totals['hits'] == 0
        else:
            assert totals['hits'] and totals['gap']
    print('All comparisons, cache bounds and accounting checks passed.')


if __name__ == '__main__':
    main()
