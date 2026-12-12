"""Standalone differential and scheduling checks. Run with python3 -B -bb."""

import random

from candidate import _WIDTH, make


def same(got, expected):
    assert type(got) is tuple and len(got) == len(expected)
    for x, y in zip(got, expected):
        assert type(x) is type(y) and x == y


def replay(initial, nodes, targets, frames):
    machine = make(initial, nodes, targets)
    inputs = list(initial)
    saved = []
    edits = {}
    for frame in frames:
        edits.update(frame)
        for i, value in frame.items():
            inputs[i] = value
        values = inputs.copy()
        for fn, parents in nodes:
            values.append(fn(*(values[p] for p in parents)))
        expected = tuple(values[i] for i in targets)
        actual = machine.apply(edits)
        same(actual, expected)
        assert not any(machine._waiting)
        assert list(edits) == list(frame)
        same(tuple(edits.values()), tuple(frame.values()))
        edits.clear()
        saved.append((actual, expected))
    for actual, expected in saved:
        same(actual, expected)


def identity(x):
    return x


def corner_cases():
    replay((), (), (), [{}, {}])
    replay((), ((lambda: None, ()), (lambda x: 9 if x is None else 0, (0,))),
           (1, 0, 1), [{}, {}])
    replay((8, 3), ((max, (1, 0)), (lambda a: a + 4, (2,))),
           (3, 2, 0, 3), [{}, {0: 2}, {}])
    replay((2, 7), ((lambda a, b, c: 100 * a + 10 * b + c, (1, 0, 1)),),
           (2,), [{}, {0: 5, 1: 6}, {1: 7}])
    replay((0, 1), (), (1, 0, 1), [{}, {0: None}, {1: "s"}, {0: b"s"}])
    replay((2,), ((identity, (0,)),), (), [{}, {0: None}, {0: b"a"}])
    values = ("", 0, None, b"", "a", b"a", "\udfff", -(1 << 63), (1 << 63) - 1)
    replay((b"",), ((identity, (0,)), (identity, (1,))), (2,),
           [{}] + [{0: value} for value in values])


def cutoff():
    # Test-only instrumentation around deterministic operations.
    calls = []

    class Observed:
        __hash__ = None

        def __init__(self, label, fn):
            self.label, self.fn = label, fn

        def __eq__(self, other):
            raise AssertionError("callbacks need no equality operation")

        def __call__(self, *args):
            calls.append(self.label)
            return self.fn(*args)

    ops = ((Observed("parity", lambda x: x % 2), (0,)),
           (Observed("scale", lambda x: x * 100), (2,)),
           (Observed("unused", identity), (0,)),
           (Observed("join", lambda x, y: x + y), (3, 1)))
    machine = make((2, 3), ops, (5, 2, 0, 5))
    all_live = ["parity", "scale", "join"]
    for edits, expected, trace in (
        ({}, (3, 0, 2, 3), all_live),
        ({1: 4, 0: 6}, (4, 0, 6, 4), ["parity", "join"]),
        ({1: 5, 0: 7}, (105, 1, 7, 105), all_live),
        ({0: 7}, (105, 1, 7, 105), []),
        ({}, (105, 1, 7, 105), []),
    ):
        same(machine.apply(edits), expected)
        assert calls == trace
        calls.clear()


def boundaries():
    def step(x):
        return (x * 31 + 1) % 100003

    def join(x, y, z):
        return (x + 3 * y + 5 * z) % 100003

    chain = []
    prev = 0
    for i in range(3 * _WIDTH + 5):
        current = 2 + i
        if i % _WIDTH == _WIDTH - 3:
            chain.append((step, (1,)))  # dead slot
            continue
        if i % _WIDTH in (0, 1, _WIDTH - 1):
            chain.append((join, (prev, 1, prev)))
        else:
            chain.append((step, (prev,)))
        prev = current
    replay((1, 2), tuple(chain), (prev, _WIDTH + 2, 0, prev),
           [{}, {1: 8, 0: 9}, {0: 15}, {1: 6}, {1: 2, 0: 1}, {}])

    count = 2 * _WIDTH + 13
    fan = ((join, (0, 1, 0)),) * count
    final = (lambda *args: sum(args), tuple(range(2, count + 2)))
    replay((3, 4), fan + (final,), (count + 2, 2, _WIDTH + 1),
           [{}, {1: 7, 0: 8}, {0: 3}, {1: 4}, {}])


def switches():
    def normalize(x):
        return x % 2 if type(x) is int else x

    count = _WIDTH + 11
    chain = ((normalize, (0,)),) + tuple((identity, (i + 1,)) for i in range(1, count))
    nodes = chain + ((identity, (1,)),)
    targets = (count + 1, count + 2, 0, count + 1)
    machine = make((b"old", 1), nodes, targets)
    first = machine.apply({})
    same(first, (b"old", 1, b"old", b"old"))
    same(machine.apply({0: "value"}), ("value", 1, "value", "value"))
    assert machine._hot is not None
    # A separate input changes only the independent final node.
    same(machine.apply({1: 3}), ("value", 3, "value", "value"))
    same(machine.apply({0: b"value"}), (b"value", 3, b"value", b"value"))
    same(machine.apply({0: bytes(bytearray(b"value"))}), (b"value", 3, b"value", b"value"))
    same(machine.apply({0: 4}), (0, 3, 4, 0))
    assert machine._hot is not None
    # A dense prediction encounters saturation and switches back.
    same(machine.apply({0: 6}), (0, 3, 6, 0))
    assert machine._hot is None
    same(machine.apply({0: 8}), (0, 3, 8, 0))
    same(first, (b"old", 1, b"old", b"old"))


def mix(*args):
    acc = 17
    for x in args:
        if type(x) is int:
            token = x
        elif type(x) is bytes:
            token = 13 + sum(x)
        elif type(x) is str:
            token = 31 + sum(map(ord, x))
        else:
            token = 1
        acc = (acc * 37 + token) % 1009
    return (acc, None, str(acc), bytes([acc % 256]))[acc % 4]


def generated(seed):
    rng = random.Random(seed)
    pool = (0, 1, None, b"", "", "a", b"a", "\u03b1", b"\xff", -(1 << 63))
    initial = tuple(rng.choice(pool) for _ in range(23))
    nodes = []
    for i in range(len(initial), len(initial) + 2 * _WIDTH + 37):
        args = tuple(rng.randrange(i) for _ in range(rng.randrange(6)))
        nodes.append((mix, args + (i - 1,)))
    targets = tuple(rng.randrange(len(initial) + len(nodes)) for _ in range(40))
    frames = [{}]
    for _ in range(36):
        keys = rng.sample(range(len(initial)), rng.choice((0, 1, 3, 12, 23)))
        frames.append({i: rng.choice(pool) for i in keys})
    replay(initial, tuple(nodes), targets, frames)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable assertions")
    corner_cases()
    cutoff()
    boundaries()
    switches()
    generated(1)
    generated(2)
    print("All target, cutoff, boundary and replay checks passed.")
