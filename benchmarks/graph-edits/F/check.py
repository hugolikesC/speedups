"""Adversarial comparisons with complete topological recomputation."""

import sys
from random import Random

if __package__:
    from .candidate import make
else:
    from candidate import make


def same(actual, expected):
    return (type(actual) is tuple and len(actual) == len(expected)
            and all(type(x) is type(y) and x == y for x, y in zip(actual, expected)))


def replay(initial, nodes, targets, frames):
    engine = make(initial, nodes, targets)
    inputs = list(initial)
    previous = []
    edits = {}
    for frame in frames:
        edits.update(frame)
        for k, x in frame.items():
            inputs[k] = x
        values = inputs.copy()
        for fn, parents in nodes:
            values.append(fn(*(values[i] for i in parents)))
        expected = tuple(values[i] for i in targets)
        refs = sys.getrefcount(edits) if hasattr(sys, "getrefcount") else None
        actual = engine.apply(edits)
        if refs is not None:
            assert sys.getrefcount(edits) == refs
        assert list(edits) == list(frame) and same(tuple(edits.values()), tuple(frame.values()))
        assert same(actual, expected), (len(previous), actual, expected)
        previous.append((actual, expected))
        edits.clear()
    assert all(same(result, expected) for result, expected in previous)
    return [result for result, _ in previous]


class Combine:
    __hash__ = None

    def __eq__(self, other):
        raise AssertionError("compared a callback")

    def __bool__(self):
        raise AssertionError("tested a callback for truth")

    def __call__(self, *args):
        h = 17
        for x in args:
            if x is None:
                code = 0
            elif type(x) is str:
                code = 1 + sum(map(ord, x))
            elif type(x) is bytes:
                code = 2 + sum(x)
            else:
                code = 3 + x
            h = (h * 65537 + code) & 0x7fffffff
        return (h, str(h), h.to_bytes(4, "big"), None)[h % 4]


def small():
    replay((), (), (), [{}, {}])
    replay((), ((lambda: None, ()), (lambda: 5, ())), (0, 1, 0), [{}, {}])
    replay((1,), ((abs, (0,)),), (), [{}, {0: -2}])
    replay((1,), (), (0,), [{}, {0: None}, {0: b""}])
    got = replay((8, 3), ((max, (1, 0)), (lambda x: x + 4, (2,))),
                 (3, 2, 0, 3), [{}, {0: 2}, {}])
    assert got == [(12, 8, 8, 12), (7, 3, 2, 7), (7, 3, 2, 7)]

    # An edited input reaches a join directly and through a longer path.
    nodes = ((lambda x: x + 1, (0,)), (lambda x: 2 * x, (2,)),
             (lambda x, y, z: 100 * x + 10 * y + z, (3, 1, 3)),
             (lambda: 7, ()), (lambda x, y: 10 * x + y, (4, 5)))
    for edit in ({1: 5, 0: 3}, {0: 3, 1: 5}):
        replay((1, 2), nodes, (6, 4, 0, 4, 5), [{}, edit, {}, edit])

    # Unchanged outputs can mask edits to a branch that is selected later.
    nodes = ((lambda x: x * 2, (2,)), (lambda t, a, b: b if t else a, (0, 1, 3)))
    replay((0, 10, 20), nodes, (4,), [{}, {2: 91}, {0: 1}, {0: 0, 1: 182}])
    nodes = ((lambda a, b: a + b, (0, 1)), (lambda x, z: 100 * x + z, (3, 2)))
    replay((3, 7, 1), nodes, (4,), [{}, {1: 3, 0: 7, 2: 9}, {0: 8}])

    mixed = (b"x", "x", b"", "", None, 0, -(1 << 63), (1 << 63) - 1, "\ud800")
    fn = Combine()
    nodes = ((lambda x: x, (0,)), (fn, (1,)), (fn, (1, 2, 1, 0)))
    replay(("x",), nodes, (0, 1, 2, 3), [{}] + [{0: x} for x in mixed] * 3)


def paths():
    def increment(x):
        return x + 1

    for length in (1, 31, 65, 1025, 5000):
        nodes = tuple((increment, (i,)) for i in range(length))
        replay((0,), nodes, (length,), [{}, {0: 1}, {0: 1}, {0: -3}, {}])

    # Alternate sparse, medium, dense and all-no-op batches across one graph.
    m = 32
    nodes = []
    leaves = []
    for k in range(m):
        parent = k
        for _ in range(9):
            nodes.append((increment, (parent,)))
            parent = m + len(nodes) - 1
        leaves.append(parent)
    nodes.append((lambda *xs: sum(xs), tuple(leaves) + (0, leaves[3])))
    targets = (m + len(nodes) - 1, leaves[0], leaves[-1], 9, leaves[0])
    frames = [{}]
    for step, size in enumerate((5, 5, 1, 32, 32, 7, 2, 16, 5, 32, 3, 1), 1):
        change = {(i + step) % m: 500 * step + i for i in range(size)}
        frames.extend([change, change.copy(), {}])
        if size == 5:
            # Same roots with fresh values, then a reversal. The next group
            # shifts the roots and exercises a different dependency mask.
            frames.extend([{k: x + 10_000 for k, x in change.items()}, change.copy()])
    replay(tuple(range(m)), tuple(nodes), targets, frames)

    for fan in (31, 64, 129, 513):
        nodes = [(lambda x, y: x - y, (0, 1))]
        nodes.extend((lambda x: x * 3, (2,)) for _ in range(fan))
        nodes.append((lambda *xs: sum(xs), tuple(range(3, fan + 3))))
        nodes.extend((increment, (0,)) for _ in range(10))  # Unused.
        replay((0, 0), tuple(nodes), (fan + 3, 2, 3),
               [{}, {0: 4}, {1: 4}, {1: 11, 0: 11}, {0: 3}, {1: 3}])


def randomized():
    fn = Combine()
    rng = Random(27931)
    values = (0, None, "x", b"x", 7, -3, b"", "", "Ω")
    for _ in range(22):
        m = rng.randrange(1, 20)
        initial = tuple(rng.choices(values, k=m))
        nodes = tuple((fn, tuple(rng.choices(range(i), k=rng.randrange(6))))
                      for i in range(m, m + 145))
        targets = tuple(rng.choices(range(m + len(nodes)), k=rng.randrange(1, 25)))
        frames = [{}] + [{i: rng.choice(values) for i in rng.sample(range(m), rng.randrange(m + 1))}
                         for _ in range(28)]
        replay(initial, nodes, targets, frames)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    small()
    paths()
    randomized()
    print("PASS exact DAG outputs, changes of type, propagation, joins, chains and reuse")
