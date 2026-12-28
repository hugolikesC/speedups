"""Small prefix, state and representation checks for experiment.py."""

from itertools import product
from random import Random

from experiment import Direct, Guarded, Runs, Slots


def key(group, x):
    return (x // (1 + abs(group) % 5)) % 3 - 1


def build(i, tag):
    return (i, tag, i * tag)


def invariant(engine):
    runs = 0
    for group, pos, stack in engine.groups:
        start, previous = 0, None
        for end, tag in reversed(stack):
            assert start < end <= len(pos) and tag != previous
            for i in pos[start:end]:
                assert engine.owners[i] == group
                assert engine.values[i] == build(i, tag)
            start, previous = end, tag
        assert all(engine.values[i] is None for i in pos[start:])
        runs += len(stack)
    w = engine.work
    assert runs == w.pushes - w.pops and runs <= w.peak <= len(engine.owners)
    assert w.pops <= w.pushes <= w.keys
    assert w.tests <= w.pops + w.keys


def compare(owners, trace):
    engines = [cls(owners, key, build) for cls in (Direct, Slots, Runs, Guarded)]
    history = []
    decisions = items = 0
    for count, (x, n) in enumerate(trace, 1):
        expected = tuple(build(i, key(owners[i], x)) for i in range(n))
        decisions += len(set(owners[:n]))
        items += n
        for engine in engines:
            w = engine.work
            old_pops, old_builds = w.pops, w.builds
            answer = engine.apply(x, n)
            assert type(answer) is tuple and answer == expected
            assert engine.work.keys == decisions
            history.append((answer, expected))
            if isinstance(engine, Runs):
                invariant(engine)
                assert w.pops - old_pops <= 2 * (w.builds - old_builds)
                assert w.bounds <= w.builds + 3 * decisions + count
        assert engines[0].work.builds == items
        assert engines[1].work.builds == engines[2].work.builds
    del engine, engines
    assert all(actual == expected for actual, expected in history)


def main():
    # All four-step traces of two inputs and four prefix sizes.
    for trace in product(tuple(product((0, 1), range(4))), repeat=4):
        compare((5, -3, 5), trace)
    compare((0,) * 16, [(n % 2, n) for n in range(16, 0, -1)] + [(1, 16), (0, 16)])
    compare((0, 1, 0, 1, 0), [(0, 5), (1, 1), (1, 5), (1, 2), (0, 5)])
    compare((0, 2) * 9, [(0, 15), (1, 7), (1, 7), (2, 3), (1, 5),
                         (1, 7), (0, 15), (0, 18)])
    for seed in (1, 2):
        rng = Random(seed)
        for size in (1, 8, 31, 70):
            owners = tuple(rng.randrange(-4, 5) for _ in range(size))
            compare(owners, [(rng.randrange(-9, 10), rng.randrange(size + 1))
                             for _ in range(80)])
    print("All prefix, lifetime and stack checks passed.")


if __name__ == "__main__":
    main()
