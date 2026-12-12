"""Synthetic differential and propagation checks. Run python3 -B -bb check.py."""

from operator import add
from random import Random

from candidate import make


class Fold:
    """One callable can appear at different nodes, including with zero parents."""

    __hash__ = None

    def __eq__(self, other):
        raise AssertionError("callbacks must not be compared")

    __lt__ = __le__ = __gt__ = __ge__ = __ne__ = __eq__

    def __call__(self, *args):
        value = 17
        for c in repr(args):
            value = (131 * value + ord(c)) % 65521
        return value


def _choose(flag, left, right):
    return right if flag else left


def _verify(actual, expected):
    if type(actual) is not tuple or len(actual) != len(expected):
        raise AssertionError("wrong output type or length")
    for i, (a, b) in enumerate(zip(actual, expected)):
        if type(a) is not type(b) or a != b:
            raise AssertionError(f"target {i} returned {a!r}, expected {b!r}")


def _compare(initial, nodes, targets, frames):
    """Replay the complete graph independently, including all unused nodes."""
    engine = make(initial, nodes, targets)
    inputs = list(initial)
    kept, edits = [], {}
    for frame in frames:
        edits.clear()
        edits.update(frame)
        for index, value in frame.items():
            inputs[index] = value
        values = inputs.copy()
        for fn, parents in nodes:
            values.append(fn(*(values[p] for p in parents)))
        expected = tuple(values[t] for t in targets)
        actual = engine.apply(edits)
        _verify(actual, expected)
        if repr(edits) != repr(frame):
            raise AssertionError("caller edits changed")
        kept.append((actual, expected))
    edits.clear()
    for actual, expected in kept:
        _verify(actual, expected)
    return len(kept)


def _generated(seed):
    rng = Random(seed)
    pool = (None, b"", "", b"token", "token", "\u03b2", b"\x00", -1, 0, 1,
            -(1 << 63), (1 << 63) - 1)
    initial = tuple(rng.choice(pool) for _ in range(24))
    nodes = []
    ops = (Fold(), Fold())
    for j in range(160):
        limit = len(initial) + j
        fn = _choose if j % 5 == 1 else rng.choice(ops)
        count = 3 if fn is _choose else rng.randrange(6)
        parents = tuple(rng.randrange(limit) for _ in range(count))
        nodes.append((fn, parents))
    limit = len(initial) + len(nodes)
    targets = (0, limit - 1, 0, limit - 2) + tuple(rng.randrange(limit) for _ in range(32))
    frames = [{}]
    for step in range(40):
        width = (1, 2, 0, 24, 1, 12)[step % 6]
        frames.append({i: rng.choice(pool) for i in rng.sample(range(24), width)})
    return _compare(initial, tuple(nodes), targets, frames)


def _trace(initial, nodes, targets, frames, call_total=None):
    """Instrument a second replay. Only a changed immediate parent can fire a job."""
    m = len(initial)
    live = set(targets)
    for i in range(m + len(nodes) - 1, m - 1, -1):
        if i in live:
            live.update(nodes[i - m][1])
    calls = []

    def observe(i, fn):
        def wrapped(*args):
            calls.append(i)
            return fn(*args)
        return wrapped

    observed = tuple((observe(i, fn), parents)
                     for i, (fn, parents) in enumerate(nodes, m))
    engine = make(initial, observed, targets)
    inputs = list(initial)
    previous = None
    observed_count = 0
    for frame in frames:
        for i, value in frame.items():
            inputs[i] = value
        values = inputs.copy()
        for fn, parents in nodes:
            values.append(fn(*(values[p] for p in parents)))
        if previous is None:
            expected = [i for i in range(m, len(values)) if i in live]
        else:
            changed = {i for i, (a, b) in enumerate(zip(previous, values))
                       if type(a) is not type(b) or a != b}
            expected = [i for i, (_, parents) in enumerate(nodes, m)
                        if i in live and any(p in changed for p in parents)]
        _verify(engine.apply(frame), tuple(values[t] for t in targets))
        if sorted(calls) != expected:
            raise AssertionError(f"expected calls to {expected}, got {calls}")
        previous = values
        observed_count += len(calls)
        calls.clear()
    if call_total is not None and observed_count != call_total:
        raise AssertionError(f"expected {call_total} calls, got {observed_count}")
    return len(frames)


def _waves():
    # Three jobs at the first level. The middle job ends with a parity
    # check. Its input can change without triggering the next level.
    nodes = (
        (lambda x: x + 10, (0,)), (lambda x: x + 20, (1,)),
        (lambda x: x + 30, (2,)), (lambda x: x % 2, (5,)),
        (add, (4, 4)), (add, (7, 7)), (add, (6, 6)),
        (lambda *args: sum(args), (8, 9, 10, 3, 4)),
        (add, (2, 3)),  # Unused.
        (abs, (11,)),
    )
    frames = [
        {}, {0: 1, 1: 2, 2: 3},  # Mid-level cutoff after a changed prefix.
        {1: 3, 2: 4, 0: 2},       # All three jobs change.
        {1: 5},                   # Intermediate target changes, tail stays equal.
        {3: 12},                  # Only a long edge fires.
        {0: 2, 1: 5, 2: 4, 3: 12},
        {0: 4, 2: 1},             # Two changes cancel at the join.
        {2: 2, 3: 10, 1: 0, 0: 0}, {},
    ]
    return _trace((0, 0, 0, 8), nodes, (13, 11, 5, 7, 4, 9, 3, 13), frames)


def _static_and_dynamic():
    # A static chain also feeds the first dynamic level. Replacing every
    # input can include an equal middle edit, in arbitrary insertion order.
    nodes = (
        (lambda: 4, ()), (lambda x: x + 1, (3,)),
        (add, (0, 4)), (add, (1, 3)), (add, (2, 4)),
        (lambda a, b, c: a + b + c, (5, 6, 7)),
    )
    frames = [{}, {0: 1, 1: 0, 2: 1}, {1: 2, 2: 2, 0: 2},
              {2: 1, 0: 2, 1: 3}, {2: 1, 0: 2, 1: 3}, {}]
    return _trace((0, 0, 0), nodes, (4, 8, 5, 6, 7, 8), frames)


def _equal_values():
    # Recreate equal objects. The stable bytes should stop the chain even
    # when the intermediate target and the input both change.
    nodes = (
        (lambda s: s.upper(), (0,)),
        (lambda s: (s[:1] * 16).encode("ascii"), (1,)),
        (lambda data: data + b"!", (2,)),
    )
    frames = [{}, {0: "ab"}, {0: "ac"}, {0: "dc"}, {0: "".join(["d", "c"])}]
    return _trace(("AB",), nodes, (1, 2, 3), frames)


def _channels():
    # Same graph, contrasting changes. Include initialization in both counts.
    width, depth = 64, 12
    initial = tuple(range(width))
    size = width * depth

    def inc(x):
        return x + 1

    nodes = tuple((inc, (i,)) for i in range(size))
    targets = tuple(range(size, size + width))
    sparse = [{}] + [{i: 1000 + i} for i in range(31)]
    dense = [{}] + [{i: k * width + i for i in range(width)} for k in range(1, 32)]
    return (_trace(initial, nodes, targets, sparse, call_total=1140)
            + _trace(initial, nodes, targets, dense, call_total=24576))


def check():
    fold = Fold()
    count = _compare((), (), (), [{}, {}])
    count += _compare((), ((lambda: b"constant", ()), (fold, (0, 0)), (fold, ())),
                      (2, 0, 1, 0), [{}, {}])
    count += _compare((0,), ((fold, (0, 0)),), (), [{}, {0: None}, {0: b"x"}])
    nodes = (
        (_choose, (0, 1, 2)), (fold, (4, 3, 4)), (fold, (3, 4)),
        (fold, (5, 6, 3, 5)), (lambda: None, ()), (fold, (8, 7)),
        (fold, (1, 3)), (fold, (10, 10)),
    )
    frames = [{}, {2: b"next"}, {3: 9, 0: 1}, {1: None}, {2: "next"},
              {0: 0}, {1: b"next", 0: 1}, {1: "", 2: ""}, {0: 0}, {0: 0}, {}]
    count += _compare((0, b"left", "right", 7), nodes, (7, 4, 9, 0, 8, 4, 2), frames)
    chain = tuple((abs, (i,)) for i in range(4096))
    count += _compare((-2,), chain, (4096, 0, 17, 4096), [{}, {0: -3}, {0: 3}, {}])
    for seed in (1, 2):
        count += _generated(seed)
    count += _compare((b"x",), (), (0,), [{}, {0: "x"}, {0: None}, {0: -1}, {}])
    count += _trace((None,), ((lambda x: x, (0,)), (lambda x: x, (1,))), (2,),
                    [{}, {0: b"t"}, {0: "t"}, {0: None}, {0: None}])
    count += _waves()
    count += _static_and_dynamic()
    count += _equal_values()
    count += _channels()
    return count


if __name__ == "__main__":
    print(f"OK, {check()} full replay comparisons and propagation checks")
