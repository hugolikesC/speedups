"""Check against full replay and audit this sweep's specific callback schedule."""

from itertools import product
from operator import add, sub
from random import Random

from candidate import make


def typed(values):
    # Compare types first so a bytes/str transition also works under -bb.
    return tuple((type(v), v) for v in values)


def exercise(initial, nodes, targets, frames):
    """Check the original graph and a separate copy with logging wrappers."""
    assert frames[0] == {}
    m = len(initial)
    live = set(targets)
    stack = list(live)
    while stack:
        i = stack.pop()
        if i >= m:
            for p in nodes[i - m][1]:
                if p not in live:
                    stack.append(p)
                    live.add(p)

    trace = []

    def observe(i, fn):
        def call(*args):
            trace.append((i, typed(args)))
            return fn(*args)
        return call

    wrapped = tuple((observe(i, f), ps) for i, (f, ps) in enumerate(nodes, m))
    plain = make(initial, nodes, targets)
    logged = make(initial, wrapped, targets)
    inputs, previous = list(initial), None
    edits, saved, calls = {}, [], []

    for frame, changes in enumerate(frames):
        edits.clear()
        edits.update(changes)
        for p, replacement in changes.items():
            inputs[p] = replacement
        full = inputs.copy()
        expected_trace = []
        for i, (fn, parents) in enumerate(nodes, m):
            args = tuple(full[p] for p in parents)
            if i in live and (
                previous is None or typed(args) != typed(previous[p] for p in parents)
            ):
                expected_trace.append((i, typed(args)))
            full.append(fn(*args))
        expected = typed(full[p] for p in targets)

        for graph in plain, logged:
            result = graph.apply(edits)
            assert type(result) is tuple and typed(result) == expected, (frame, result)
            assert tuple(edits.items()) == tuple(changes.items()), "edits were mutated"
            saved.append((result, expected))
        assert trace == expected_trace, (frame, trace, expected_trace)
        calls.append(tuple(i for i, _ in trace))
        trace.clear()
        previous = full

    edits.clear()
    assert all(typed(output) == expected for output, expected in saved)
    return calls


class First:
    """A single opaque, unhashable callable used at many distinct nodes."""
    __hash__ = None

    def __eq__(self, other):
        raise AssertionError("compared callbacks")

    def __call__(self, *args):
        return args[0] if args else None


def mix(*args):
    def score(x):
        if x is None:
            return 11
        if type(x) is int:
            return x
        return len(x) + (3 if type(x) is bytes else 7)
    return sum(i * score(x) for i, x in enumerate(args, 1)) % 17


def edge_cases():
    first = First()
    exercise((), (), (), [{}, {}])
    exercise((), ((first, ()), (first, (0,))), (1,), [{}, {}])
    exercise((None,), ((first, (0,)),), (), [{}, {0: 4}, {}])
    exercise((b"", 1), (), (0, 0), [{}, {1: 2}, {0: ""}, {0: None}, {}])
    exercise((8, 3), ((max, (1, 0)), (lambda x: x + 4, (2,))),
             (3, 2, 0, 3), [{}, {0: 2}, {}])

    # A diamond with cancellation at different depths, repeated arguments,
    # a constant, an input target, duplicate targets and an unused consumer.
    nodes = (
        (lambda: 9, ()), (add, (0, 1)), (sub, (0, 1)), (add, (4, 4)),
        (add, (5, 3)), (lambda *xs: sum(xs), (6, 7, 2, 7)),
        (first, (8,)), (first, (0,)),
    )
    calls = exercise((4, 6, 1), nodes, (9, 2, 6, 9, 3, 0),
                     [{}, {0: 5, 1: 5}, {1: 8}, {2: 2, 1: 9, 0: 6}, {2: 2}, {}])
    assert calls == [(3, 4, 5, 6, 7, 8, 9), (4, 5, 7, 8, 9),
                     (4, 5, 6, 7, 8), (4, 5, 6, 8, 9), (), ()]

    # Newly allocated but equal bytes must stop propagation.
    def lower(s):
        return s.lower().encode("ascii")

    calls = exercise(("Alpha",), ((lower, (0,)), (first, (1,))), (2,),
                     [{}, {0: "ALPHA"}, {0: "Beta"}, {0: "beta"}])
    assert calls == [(1, 2), (1,), (1, 2), (1,)]

    # An edit touches only a late fourth argument. A separate projected input
    # has no children. The last frame must choose the earlier of two entries.
    nodes = ((first, (0,)), (first, ()), (first, (5,)),
             (mix, (1, 2, 6, 3)), (first, (8,)), (first, (9,)))
    calls = exercise((3, 4, 5, 6, 7), nodes, (4, 10, 7),
                     [{}, {3: 11}, {4: b"target"}, {3: 13, 0: 2}])
    assert calls == [(5, 6, 7, 8, 9, 10), (8, 9, 10), (), (5, 7, 8, 9, 10)]

    chain = tuple((first, (i,)) for i in range(1800))
    exercise((None,), chain, (1800,), [{}, {0: -(1 << 63)}, {0: (1 << 63) - 1}, {}])
    fan = tuple((first, (0,)) for _ in range(128))
    join = (mix, tuple(range(128, 0, -1)) * 2)
    exercise((9,), fan + (join,), (129, 20), [{}, {0: 1}, {0: b""}, {0: ""}])


def exhaustive():
    # All transitions between three-input states over three different types.
    first = First()
    nodes = ((first, (0,)), (mix, (1, 0)), (first, (2, 3, 2)),
             (mix, (3, 4, 5, 0)), (first, (6,)), (first, (2,)))
    states = [dict(enumerate(row)) for row in product((None, b"", ""), repeat=3)]
    frames = [{}] + [edit for a in states for b in states for edit in (a, b)]
    exercise((None, None, None), nodes, (7, 6, 4, 0, 5, 7), frames)
    return len(states) ** 2


def small_graphs():
    # Every ordered parent list of length 0, 1 or 2 at three consecutive nodes.
    first = First()
    choices = [
        [ps for n in range(3) for ps in product(range(i), repeat=n)]
        for i in (2, 3, 4)
    ]
    frames = [{}, {0: 5}, {1: None}, {1: 1, 0: 0}, {0: 0}, {}]
    count = 0
    for a, b, c in product(*choices):
        nodes = ((mix, a), (first, b), (mix, c))
        exercise((0, 1), nodes, (4, 0, 4), frames)
        count += 1
    assert count == 7 * 13 * 21
    return count


def random_graphs():
    rng = Random(7193)
    pool = (None, 0, -1, 8, -(1 << 63), (1 << 63) - 1, "", "Å", b"", b"\xff")
    funcs = (First(), mix, lambda *xs: xs[-1] if xs else b"", lambda *xs: 0)
    count = 80
    for _ in range(count):
        m = rng.randrange(9)
        initial = tuple(rng.choice(pool) for _ in range(m))
        nodes = []
        for i in range(m, m + rng.randrange(1, 42)):
            n = rng.choice((0, 1, 1, 2, 2, 3, 4, 8)) if i else 0
            nodes.append((rng.choice(funcs), tuple(rng.randrange(i) for _ in range(n))))
        targets = tuple(rng.randrange(m + len(nodes)) for _ in range(rng.randrange(12)))
        frames = [{}]
        for _ in range(24):
            keys = rng.sample(range(m), rng.randrange(m + 1))
            frames.append({i: rng.choice(pool) for i in keys})
        exercise(initial, tuple(nodes), targets, frames)
    return count


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run check.py with assertions enabled")
    edge_cases()
    pairs, shapes, graphs = exhaustive(), small_graphs(), random_graphs()
    print(f"OK - edge cases, {pairs} ordered transitions, "
          f"{shapes} small graphs, {graphs} random graphs")
