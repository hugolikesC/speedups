"""Black-box differential checks for an editable graph factory. Python 3.10+."""

from itertools import product


class _Replay:
    """Apply edits to the inputs and rebuild every derived value from scratch."""

    def __init__(self, initial, nodes, targets):
        self.inputs = list(initial)
        self.nodes = nodes
        self.targets = targets

    def apply(self, edits):
        for index, value in edits.items():
            self.inputs[index] = value
        values = self.inputs.copy()
        for fn, parents in self.nodes:
            values.append(fn(*(values[p] for p in parents)))
        return tuple(values[t] for t in self.targets)


def reference(initial, nodes, targets):
    """A simple factory with no persistent derived state."""
    return _Replay(initial, nodes, targets)


def _same(a, b):
    # Test type first. Mixed text/bytes equality can raise under python -bb.
    return type(a) is type(b) and a == b


def _check_tuple(where, expected, actual):
    if not isinstance(actual, tuple):
        raise AssertionError(f"{where} expected tuple, got {type(actual).__name__}")
    if len(actual) != len(expected):
        raise AssertionError(f"{where} expected {len(expected)} targets, got {len(actual)}")
    for slot, (want, got) in enumerate(zip(expected, actual, strict=True)):
        if not _same(want, got):
            raise AssertionError(
                f"{where} slot {slot} expected {type(want).__name__} {ascii(want)}, "
                f"got {type(got).__name__} {ascii(got)}"
            )


def _check_edits(where, edits, before):
    if len(edits) != len(before) or any(
        key is not old_key or value is not old_value
        for (key, value), (old_key, old_value) in zip(edits.items(), before)
    ):
        raise AssertionError(f"{where} caller's edits changed")


class _Audit:
    def __init__(self):
        self.saved = []
        self.parameters = []

    def bind(self, make, name, initial, nodes, targets):
        # A mutation of a shared callback could also perturb the oracle.
        self.parameters.extend((name, f, f.scale) for f, _ in nodes if isinstance(f, _Pair))
        oracle = reference(initial, nodes, targets)
        try:
            subject = make(initial, nodes, targets)
        except Exception as exc:
            raise AssertionError(f"{name} factory raised {type(exc).__name__}") from exc

        frame = 0

        def step(edits, *, reused=False):
            nonlocal frame
            where = f"{name} frame {frame}"
            frame += 1
            before = tuple(edits.items())
            expected = oracle.apply(edits)
            try:
                actual = subject.apply(edits)
            except Exception as exc:
                raise AssertionError(f"{where} apply raised {type(exc).__name__}") from exc
            _check_edits(where, edits, before)
            _check_tuple(where, expected, actual)
            self.saved.append((where, expected, actual, None if reused else edits, before))

        return step

    def finish(self):
        for name, fn, scale in self.parameters:
            if getattr(fn, "scale", None) is not scale:
                raise AssertionError(f"{name} changed a callback parameter")
        for where, expected, actual, edits, before in self.saved:
            _check_tuple(f"retained {where}", expected, actual)
            if edits is not None:
                _check_edits(f"retained {where}", edits, before)
        return len(self.saved)


class _Pair:
    """Same operation shape can have different parameters. Only calling is safe."""

    __slots__ = ("scale",)
    __hash__ = None

    def __init__(self, scale):
        self.scale = scale

    def __bool__(self):
        return False

    def __eq__(self, other):
        raise TypeError("no callback equality")

    def __call__(self, left, right):
        return self.scale * left + right


def _identity(x):
    return x


def _select(gate, yes, no):
    return yes if gate else no


def _tag(x):
    return type(x).__name__


def _total(*values):
    return sum(values)


def _tour(width, symbols):
    """Every pre-state and explicit edit pattern once, including no-op writes.

    Each coordinate can be omitted or set to any symbol. For k symbols both
    in-degree and out-degree are (k+1)**width. Full edits connect all states.
    Use Hierholzer's algorithm on symbol indices to avoid mixed-type equality.
    """
    labels = list(product(range(-1, len(symbols)), repeat=width))
    cursor = {}
    stack = [((0,) * width, None)]
    trail = []
    while stack:
        state, incoming = stack[-1]
        i = cursor.get(state, 0)
        if i == len(labels):
            stack.pop()
            if incoming is not None:
                trail.append(incoming)
        else:
            label = labels[i]
            cursor[state] = i + 1
            dest = tuple(old if new < 0 else new for old, new in zip(state, label))
            stack.append((dest, label))
    frames = [{}]
    for label in reversed(trail):
        frames.append({i: symbols[code] for i, code in enumerate(label) if code >= 0})
    return frames


def _bits():
    pair = _Pair(2)
    return (
        (lambda: 11, ()),                                  # 4
        (pair, (0, 1)),
        (pair, (2, 3)),
        (lambda a, b: a ^ b, (0, 1)),
        (_identity, (5,)),
        (_identity, (8,)),
        (lambda x, u, v, g, w, k: 2048*x + 512*u + 128*v + 64*g + 16*w + k,
         (0, 6, 9, 7, 9, 4)),                              # 10
        (pair, (7, 3)),
        (_Pair(3), (7, 3)),
        (pair, (7, 3)),
        (pair, (1, 0)),                                    # reversed parents of 5
    )


def _deep():
    nodes = []

    def append(fn, *parents):
        index = 2 + len(nodes)
        nodes.append((fn, parents))
        return index

    def flip(x):
        return 1 - x

    parent = 0
    for _ in range(2049):
        parent = append(flip, parent)
    leaves = [append(lambda x, y, weight=j: weight * x + y, parent, 1)
              for j in range(1, 130)]
    sink = append(_total, *leaves, leaves[0], leaves[-1])
    return "deep", (0, 0), tuple(nodes), (sink, parent, 1025, 1, sink), _tour(2, (0, 1))


def _wide():
    def minus(x, y):
        return x - y

    def weighted(*xs):
        return sum(i*x for i, x in enumerate(xs, 1))

    initial = tuple(range(258))
    nodes = [(minus, (0, i)) for i in range(1, 258)]
    leaves = tuple(range(258, 515))
    nodes.append((weighted, (*leaves, leaves[0], leaves[-1])))
    targets = (515, 1, 0, 515, 257, *reversed(leaves))
    boundary = (0, 1, 7, 8, 15, 16, 29, 30, 31, 32, 59, 60, 63, 64, 127, 128, 255, 256, 257)
    frames = [{}, {i: -i-1 for i in reversed(boundary)}]
    frames.extend({i: i} for i in boundary)
    frames.extend([{i: 0 for i in initial}, {}, {i: i for i in reversed(initial)}])
    return "wide", initial, tuple(nodes), targets, frames


def _ring():
    # Adjacent opposite edits cancel at one join and diverge at two others.
    def add(x, y):
        return (x + y) % 8

    width = 17
    initial = tuple(range(width))
    nodes = []
    for row in range(18):
        base = row * width
        for i in initial:
            nodes.append((add, (base + i, base + (i+1) % width)))
    targets = tuple(18*width + (5*i) % width for i in initial) + (8*width+3, 18*width)
    frames = [{}]
    for i in initial:
        j = (i + 1) % width
        frames.extend([{i: i+8}, {i: i+9, j: j-1}, {j: j}, {i: i}])
    return "ring", initial, tuple(nodes), targets, frames


_TOKENS = (None, 0, "", b"", "x", b"x", -1, -2, -(2**63), 2**63 - 1,
           "\x00", "\ud800", b"\xff", "é", "e\u0301", 1)


def _cases():
    yield "empty", (), (), (), [{}, {}]
    yield "example", (8, 3), (
        (max, (1, 0)), (lambda a: a + 4, (2,)),
    ), (3, 2, 0, 3), [{}, {0: 2}, {}]

    yield "constants", (), (
        (lambda: None, ()), (lambda: b"ab", ()), (lambda: "ab", ()),
        (lambda: 42, ()), (lambda x, y: x + y, (1, 1)),
    ), (3, 4, 0, 2, 1, 0), [{}, {}, {}]

    yield "no-targets", (3, 5), (
        (min, (1, 0)), (_total, (2, 2, 0)), (_identity, (3,)),
    ), (), [{}, {1: 0}, {0: 9, 1: 9}, {}]

    text = "two separately allocated strings"
    binary = text.encode()
    yield "inputs", (text, binary, None, 0, -1, -2), (), (5, 4, 3, 2, 0, 1, 0, 5), [
        {}, {0: binary.decode(), 1: bytes(bytearray(binary))}, {3: None, 2: 0},
        {1: text, 0: binary, 4: -2, 5: -1}, {5: 2**63-1, 4: -(2**63)},
        {0: b"", 1: "", 2: b"x", 3: "x"}, {0: "", 1: b"", 2: "x", 3: b"x"}, {},
    ]
    yield "cancel", (1, 5), (
        (lambda x: 2*x, (0,)), (lambda y: y+1, (1,)), (_total, (2, 3)),
    ), (4,), [{}, {0: 3, 1: 1}, {1: 2}, {0: 0}, {1: 5, 0: 1}, {}]

    yield "gate", (0, 0, 0, 99), (
        (lambda x: 2*x+1, (0,)), (_select, (1, 4, 2)),
        (_total, (4, 3)), (_total, (6, 3, 0)),
    ), (5,), [{}, {0: 4}, {0: 9, 3: 123}, {1: 1}, {2: -4}, {1: 0},
              {0: 4, 1: 1}, {0: 4}, {1: 0, 2: -4}, {3: 1}, {}]

    yield "interior-gap", (2, 5), (
        (lambda x: x+1, (0,)), (lambda y: -y, (1,)),  # node 3 is dead
        (lambda x: 2*x, (2,)), (_total, (2, 4)),
    ), (5,), [{}, {1: 7}, {0: 3}, {0: 2, 1: 5}]

    yield "diamond", (2, 4), (
        (lambda x: x % 2, (0,)), (_total, (0, 1)), (lambda x, y: x-y, (0, 1)),
        (lambda x: 2*x, (4,)), (_total, (3, 5)),
        (lambda a, b, c: 100*a + 10*b + c, (2, 6, 2)),
    ), (7, 6, 0, 7), [{}, {0: 4}, {1: 3, 0: 5}, {0: 6, 1: 6}, {1: 7}, {0: 2, 1: 4}]

    yield "derived-types", (0,), (
        (_TOKENS.__getitem__, (0,)), (_identity, (1,)), (_tag, (2,)),
    ), (2, 3, 1, 2), [{}, *({0: i} for i in range(len(_TOKENS))), {0: 0}, {}]

    yield "mixed", (None, None), (
        (_identity, (0,)), (_identity, (1,)), (lambda x, y: int(_same(x, y)), (2, 3)),
        (_tag, (2,)), (_select, (4, 5, 3)), (_tag, (3,)),
        (lambda *args: repr(args), (2, 3, 2)), (lambda: None, ()),
    ), (8, 3, 6, 4, 0, 5, 7, 2, 9, 1, 8), _tour(2, (None, 0, "", b""))

    frames = _tour(4, (0, 1))
    yield "bits", (0,) * 4, _bits(), (10, 11, 12, 3, 4, 10, 0, 13, 14), frames
    yield "bits-reversed", (0,) * 4, _bits(), (10,), [
        dict(reversed(edit.items())) for edit in frames
    ]
    yield _deep()
    yield _wide()
    yield _ring()


def _interleave(audit, make):
    # Same graph, diverging states. The caller owns the dict after each call.
    graph = ((2, 7), ((_Pair(3), (1, 0)), (_total, (2, 0))), (3, 1, 0, 2, 3))
    left = audit.bind(make, "left", *graph)
    left({})
    right = audit.bind(make, "right", *graph)
    right({})
    scratch = {}
    for step, update in (
        (left, {0: 3, 1: 5}), (right, {1: 4}), (left, {0: 0}),
        (right, {}), (left, {1: 7}), (right, {1: 5, 0: 3}),
    ):
        scratch.clear()
        scratch.update(update)
        step(scratch, reused=True)
        scratch.clear()
        scratch[0] = -17
        step({})
    scratch.clear()
    right({})
    left({})


def exercise(make):
    """Return the number of checked frames or raise AssertionError on a mismatch."""
    audit = _Audit()
    _interleave(audit, make)
    for name, initial, nodes, targets, frames in _cases():
        step = audit.bind(make, name, initial, nodes, targets)
        for edits in frames:
            # Keep the fixture independent of any deferred writes by the subject.
            step(edits.copy())
    return audit.finish()
