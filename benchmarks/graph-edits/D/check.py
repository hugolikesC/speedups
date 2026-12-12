"""Compare every returned value with a fresh, independent topological replay."""

from operator import add
from random import Random

if __package__:
    from .candidate import make
else:
    from candidate import make


def same(result, expected):
    assert type(result) is tuple and len(result) == len(expected)
    for index, (have, want) in enumerate(zip(result, expected)):
        if type(have) is not type(want) or have != want:
            raise AssertionError((index, have, want))


def replay(initial, nodes, targets, frames):
    stream = make(initial, nodes, targets)
    inputs = list(initial)
    edits = {}
    saved = []
    for frame in frames:
        edits.clear()
        edits.update(frame)
        for index, value in frame.items():
            inputs[index] = value
        values = inputs.copy()
        for function, parents in nodes:
            values.append(function(*(values[p] for p in parents)))
        expected = tuple(values[t] for t in targets)
        actual = stream.apply(edits)
        assert tuple(edits.keys()) == tuple(frame.keys())
        same(tuple(edits.values()), tuple(frame.values()))
        edits.clear()
        same(actual, expected)
        saved.append((actual, expected))
    for actual, expected in saved:
        same(actual, expected)
    return [actual for actual, _ in saved]


class Pick:
    __hash__ = None

    def __eq__(self, other):
        raise AssertionError("a callback was compared")

    def __call__(self, *items):
        return items[-1] if items else None


def basic():
    outputs = replay((8, 3), ((max, (1, 0)), (lambda a: a + 4, (2,))),
                     (3, 2, 0, 3), [{}, {0: 2}, {}])
    assert outputs == [(12, 8, 8, 12), (7, 3, 2, 7), (7, 3, 2, 7)]
    fn = Pick()
    replay((), (), (), [{}, {}])
    replay((), ((fn, ()), (fn, (0,))), (1, 0), [{}, {}])
    replay((0,), ((fn, (0,)),), (), [{}, {0: "unused"}])
    replay((1,), (), (0, 0), [{}, {0: None}, {0: b"ab"}, {}])
    frames = [{}] + [{0: x} for x in
                     (b"x", "x", None, None, 0, b"", "", -(1 << 63), (1 << 63) - 1)]
    nodes = ((fn, ()), (fn, (0,)), (fn, (1, 2)), (fn, (2, 1, 3)),
             (fn, (4, 3, 1, 4, 2, 4)))
    replay((None,), nodes, (5,), frames)
    replay((None,), nodes, (5, 0, 1, 3, 4, 5), frames)
    # A parent arriving along a short path must wait for the other path.
    diamond = ((fn, (0,)), (fn, (2,)), (add, (3, 1)),
               (lambda a, b, c: 100 * a + 10 * b + c, (4, 3, 4)))
    got = replay((0, 0), diamond, (4, 5, 0, 4),
                 [{}, {1: -1, 0: 1}, {0: 2}, {1: 0}, {}])
    assert got == [(0, 0, 0, 0), (0, 10, 1, 0), (1, 121, 2, 1),
                   (2, 222, 2, 2), (2, 222, 2, 2)]
    one = make((3,), nodes, (5,))
    two = make((9,), nodes, (5,))
    same(one.apply({}), (3,))
    same(two.apply({}), (9,))
    same(one.apply({0: b"x"}), (b"x",))
    same(two.apply({}), (9,))


def schedules():
    # Instrument pure value computations to check pruning, coalescing and order.
    calls = []

    def traced(index, op):
        def run(*args):
            calls.append(index)
            return op(*args)
        return run

    nodes = ((traced(0, lambda: 7), ()), (traced(1, abs), (1,)),
             (traced(2, abs), (0,)), (traced(3, add), (2, 3)),
             (traced(4, abs), (4,)))
    stream = make((1,), nodes, (4,))
    same(stream.apply({}), (8,))
    assert calls == [0, 1, 2, 3]
    calls.clear()
    same(stream.apply({0: 1}), (8,))
    assert calls == []
    same(stream.apply({0: -1}), (8,))
    assert calls == [2]
    calls.clear()
    same(stream.apply({0: 2}), (9,))
    assert calls == [2, 3]

    # Independent interleaved chains stress partial sweeps and bit orientation.
    width, depth = 24, 14
    n = width * depth
    nodes = tuple((traced(i, lambda a: a), (i,)) for i in range(n))
    targets = tuple(range(n, n + width))
    state = [None] * width
    calls.clear()
    stream = make(tuple(state), nodes, targets)
    same(stream.apply({}), tuple(state))
    assert calls == list(range(n))
    for lanes, value in [(range(1, width, 2), b"x"), (range(width), "x"),
                         ([0], 9), ([4, 3], 9), (range(width), None)]:
        calls.clear()
        edits = dict.fromkeys(lanes, value)
        for i in lanes:
            state[i] = value
        same(stream.apply(edits), tuple(state))
        assert calls == [i for i in range(n) if i % width in edits]

    # A full snapshot with very few actual changes must restrict the sweep.
    calls.clear()
    state[5] = "fresh"
    same(stream.apply(dict(enumerate(state))), tuple(state))
    assert calls == list(range(5, n, width))
    calls.clear()
    same(stream.apply(dict(enumerate(state))), tuple(state))
    assert not calls

    # The fourth probe stabilizes while other changed lanes are still pending.
    gates = tuple((traced(i, abs), (i,)) for i in range(width))
    stream = make((1,) * width, gates + nodes[width:], targets)
    same(stream.apply({}), (1,) * width)
    calls.clear()
    state = [2] * width
    state[3] = -1
    same(stream.apply(dict(enumerate(state))), tuple(map(abs, state)))
    assert calls == [i for i in range(n) if i < width or i % width != 3]
    calls.clear()
    same(stream.apply(dict.fromkeys(range(width), -2)), (2,) * width)
    assert calls == list(range(width)) + list(range(width + 3, n, width))

    # All operations have a changed direct parent, so no probe is needed.
    replay((None, 1), ((Pick(), (0, 1, 0, 0)),) * 80, tuple(range(2, 82)),
           [{}, {0: b"a"}, {0: "a"}, {1: None}, {}])


def long_chain():
    # Include a bypass of an entire block and an input read late in the graph.
    n = 9000
    nodes = tuple((lambda x: x + 1, (i,)) for i in range(1, n + 1))
    nodes += ((abs, (0,)), (add, (n + 2, 2)), (add, (n + 3, n + 1)))
    replay((-1, 0), nodes, (n + 4, 0, 4097, 4098, 8194, 2, n + 4),
           [{}, {0: 1}, {1: 12}, {0: -2, 1: -7}, {}, {1: -7}, {0: 3}])

    # Cross-type changes of values exported to later blocks under -bb.
    pick = Pick()
    chain = tuple((pick, (i,)) for i in range(n))
    replay((b"a",), chain, (n, 4096, 8192, 0),
           [{}, {0: "a"}, {0: b"b"}, {0: None}, {0: 7}, {0: 7}])


def mix(*xs):
    return sum((j + 1) * x for j, x in enumerate(xs)) % 257


def random_cases(seed):
    rng = Random(seed)
    for _ in range(48):
        m = rng.randint(1, 28)
        initial = tuple(rng.randrange(9) for _ in range(m))
        n = rng.randint(12, 115)
        nodes = tuple((mix, tuple(rng.randrange(i) for _ in range(rng.randrange(7))))
                      for i in range(m, m + n))
        targets = tuple(rng.randrange(m + n) for _ in range(rng.randrange(n)))
        frames = [{}]
        for count in (1, m, m // 2, m // 5, 0, 1, m, 1, 0):
            frames.append({i: rng.randrange(10) for i in rng.sample(range(m), count)})
        replay(initial, nodes, targets, frames)


if __name__ == "__main__":
    basic()
    schedules()
    long_chain()
    for seed in (1, 2):
        random_cases(seed)
    print("Passed typed replay, scheduling, long chains and 96 random graphs.")
