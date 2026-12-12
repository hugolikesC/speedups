"""Compare incremental graph results with a fresh topological pass per edit."""

from random import Random

from candidate import make


class _Mix:
    """Order-sensitive, unhashable callback with no comparison operations."""
    __hash__ = None

    def _compare(self, other):
        raise AssertionError("callbacks cannot be compared")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = _compare

    def __call__(self, *args):
        value = 17
        for x in args:
            if x is None:
                code = 3
            elif type(x) is int:
                code = x * 4
            elif type(x) is bytes:
                code = 4 * sum(x) + 1
            else:
                code = 4 * sum(map(ord, x)) + 2
            value = (257 * value + code) % 2147483647
        return value


def _copy(x):
    return x


def _choose(test, yes, no):
    return yes if test else no


def _cases():
    mix = _Mix()
    yield (), (), (), [{}, {}]
    yield (), ((mix, ()), (_copy, (0,)), (mix, (0, 1, 0))), (2, 0, 1, 2), [{}, {}]
    yield ("", b"", None), (), (2, 1, 0, 2), [{}, {1: "", 0: b""}, {2: 0}, {}]

    # Both a direct edge and several unequal-length paths lead from 0 to 11.
    # Nodes 13 and 15 share a callback and parents. Node 14 is unused.
    nodes = (
        (_copy, (0,)), (_copy, (5,)), (_copy, (6,)),
        (mix, (0, 0, 7, 1)), (_choose, (3, 1, 2)), (mix, (7, 9)),
        (mix, (5, 10, 0, 8, 9, 8)), (mix, ()), (mix, (1, 0)),
        (mix, (4,)), (mix, (1, 0)), (mix, (0, 1)),
    )
    frames = [{}, {1: b"x", 0: "x"}, {0: "x"}, {3: 0, 2: ""},
              {0: None, 2: b""}, {4: 7}, {0: -(1 << 63), 1: (1 << 63) - 1},
              {2: None, 3: 1, 0: b"x", 1: "x"}, {}]
    for targets in ((), (11, 8, 7, 0, 9, 10, 12, 11, 1, 3, 13, 16, 15, 9)):
        yield (b"x", "x", None, 1, 42), nodes, targets, frames

    chain = tuple((_copy, (i,)) for i in range(2049))
    yield (0,), chain, (2049, 0, 1, 2049), [{}, {0: b""}, {0: ""}, {0: None}, {}]

    pool = (None, -3, 0, 9, "", "x", "λ", b"", b"x", b"\xff")
    for seed in (1, 2):
        rng = Random(seed)
        initial = tuple(rng.choice(pool) for _ in range(12))
        graph = []
        for j in range(160):
            i = len(initial) + j
            fn, arity = rng.choice(((_copy, 1), (_choose, 3), (mix, 4), (mix, 6)))
            parents = (i - 1,) + tuple(rng.randrange(i) for _ in range(arity - 1))
            graph.append((fn, parents))
        targets = rng.sample(range(i + 1), 48) + [i, i, 0]
        edits = [{}]
        for size in (1, 2, 0, 1, 12, 5, 1, 1) * 4:
            edits.append({k: rng.choice(pool) for k in rng.sample(range(12), size)})
        yield initial, tuple(graph), tuple(targets), edits

    # A short prefix expands into many dirty nodes. Alternate heap edits
    # with large edit sets and a repetition of the previous assignments.
    initial = tuple(range(32))
    nodes = [(_copy, (0,)), (mix, (32, 1))]
    nodes.extend((mix, (33, j % 32, 33)) for j in range(120))
    nodes.extend((mix, (34 + j, 33, 34 + j, 2)) for j in range(120))
    nodes.append((mix, tuple(range(154, 274))))
    all_edits = {i: i + 1 for i in reversed(range(32))}
    frames = [{}, {0: 11}, {2: 12}, all_edits, all_edits.copy(),
              {0: b"x", 1: "x"}, {31: None}, {}, {0: 0, 1: 1}]
    yield initial, tuple(nodes), (274, 32, 0, 33, 274), frames

    # A target near the end of the numbering has a very small ancestor set.
    initial = tuple(range(128))
    nodes = tuple((mix, (i % 128, i % 128)) for i in range(254))
    yield initial, nodes, (381, 0, 380, 381), [{}, {9: 13}, {125: 2}, {0: b""}]


def _same(actual, expected):
    return (type(actual) is tuple and len(actual) == len(expected)
            and all(type(a) is type(b) and a == b for a, b in zip(actual, expected)))


def verify(make):
    """Return the number of independently checked output tuples."""
    saved = []
    for case, (initial, nodes, targets, frames) in enumerate(_cases()):
        engine = make(initial, nodes, targets)
        state = list(initial)
        for frame, replacements in enumerate(frames):
            for k, value in replacements.items():
                state[k] = value
            values = state.copy()
            for fn, parents in nodes:
                values.append(fn(*(values[p] for p in parents)))
            expected = tuple(values[t] for t in targets)
            edits = replacements.copy()
            actual = engine.apply(edits)
            if not _same(actual, expected):
                raise AssertionError(f"wrong output in case {case}, frame {frame}")
            if (not _same(tuple(edits), tuple(replacements))
                    or not _same(tuple(edits.values()), tuple(replacements.values()))):
                raise AssertionError("modified edits")
            edits.clear()
            saved.append((actual, expected))
    if any(not _same(a, b) for a, b in saved):
        raise AssertionError("earlier result changed")
    return len(saved)


def call_counts(initial, nodes, targets, frames):
    """Observe executions and predict them from consecutive full solutions."""
    size = len(initial)
    needed = set(targets)
    for i in reversed(range(len(nodes))):
        if size + i in needed:
            needed.update(nodes[i][1])
    observed = []

    def counted(i, fn):
        def call(*args):
            observed.append(i)
            return fn(*args)
        return call

    wrapped = tuple((counted(i, fn), ps) for i, (fn, ps) in enumerate(nodes, size))
    engine = make(initial, wrapped, targets)
    state = list(initial)
    previous = None
    counts = []
    for edits in frames:
        for i, value in edits.items():
            state[i] = value
        values = state.copy()
        expected = []
        for i, (fn, ps) in enumerate(nodes, size):
            values.append(fn(*(values[p] for p in ps)))
            if i in needed and (previous is None or any(
                type(previous[p]) is not type(values[p]) or previous[p] != values[p]
                for p in ps
            )):
                expected.append(i)
        result = engine.apply(edits.copy())
        assert _same(result, tuple(values[p] for p in targets))
        assert observed == expected, (observed, expected)
        counts.append(len(observed))
        observed.clear()
        previous = values
    return counts


def main():
    frames = verify(make)
    for args in _cases():
        call_counts(*args)

    nodes = ((lambda x, y: x + y, (0, 1)), (lambda x: 2 * x, (3,)),
             (lambda x, y: x + y, (4, 4)), (_copy, (2,)))
    edits = [{}, {0: 6, 1: 6}, {2: 4}, {1: 6}, {0: 7}, {}]
    counts = call_counts((5, 7, 100), nodes, (5, 0, 5), edits)
    assert counts == [3, 1, 0, 0, 3, 0]
    print("OK.", frames, "differential frames and exact callback traces.")
    print("Calls in the six-frame example", counts)


if __name__ == "__main__":
    main()
