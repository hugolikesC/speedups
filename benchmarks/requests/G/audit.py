"""Differential tests for conditional, nested scalar questions."""

from itertools import product
from random import Random
from weakref import ref


class _Replay:
    def __init__(self, initial, count, compute):
        self.values = list(initial)
        self.compute = compute
        self.memo = {}

    def ask(self, q):
        if q not in self.memo:
            self.memo[q] = self.compute(q, self.values.__getitem__, self.ask)
        return self.memo[q]

    def apply(self, edits, requests):
        self.memo.clear()
        for i, value in edits.items():
            self.values[i] = value
        return tuple(map(self.ask, requests))


def reference(initial, count, compute):
    """Recompute from the current inputs with sharing only inside one call."""
    return _Replay(initial, count, compute)


def _constant(q, read, ask):
    return (None, b"", "", -1, 10**18)[q]


def _example(q, read, ask):
    if q == 0:
        return read(0) * 2
    if q == 1:
        return read(1) + 1
    return ask(read(2))


def _switch(q, read, ask):
    if q < 3:
        return read(q)
    if q == 3:
        return ask(ask(2))
    if q == 4:
        return read(ask(2))
    return 10 * ask(3) + ask(4)


def _kind(q, read, ask):
    # The number stays zero while its meaning switches between two namespaces.
    if q == 0:
        return read(1)
    if q == 1:
        return ask(0) if read(2) else read(0)
    return 10 * ask(1) + 1


def _join(q, read, ask):
    if q == 0:
        return read(0) % 2
    if q == 1:
        return read(1)
    if q == 2:
        return 10 * ask(0) + ask(1)
    return ask(1) - ask(0)


class _Alias:
    """Repeated identifiers belong to different input and question spaces."""

    __slots__ = ("__weakref__",)
    __hash__ = None

    def __bool__(self):
        return False

    def __call__(self, q, read, ask):
        if q < 2:
            return read(1 - q)
        if q == 2:
            return 1000 * read(0) + 100 * ask(0) + 10 * read(0) + ask(0)
        answer = ask(2)
        return 10000 * read(2) + answer  # The parent reads after a nested call.


_VALUES = (None, 0, "", b"", "x", b"x", 1, -1, -2, 10**18, -(10**18),
           "\x00", "\ud800", b"\xff", "é", "e\u0301")


def _typed(q, read, ask):
    if q < 2:
        return read(q + 1)
    if q == 2:
        return ask(read(0))
    if q == 3:
        return type(ask(2)).__name__
    if q == 4:
        return read(4 if type(ask(2)) is str else 3)
    if q == 5:
        return _VALUES[read(5)]  # Changing an integer can yield bytes, text or None.
    if q == 6:
        return type(ask(5)).__name__
    return repr((ask(5), ask(2), read(0), ask(5)))


def _wide(q, read, ask):
    if q < 257:
        return read(256 - q)
    if q == 257:
        return sum(ask(i) for i in range(257))
    if q == 258:
        return ask(read(257))
    return ask(258) + 1000 * ask(257) + read(256)


def _ladder(q, read, ask):
    # At most one block of 23 links is active. Old traces can span 1,104.
    if q and read(1 + (q - 1) // 23):
        return 1 + ask(q - 1)
    return read(0)


def _bits(q, read, ask):
    if q < 2:
        return read(q + 1)
    if q == 2:
        return ask(read(0))
    child = ask(2)
    return 2 * child + ask(child)


def _tour():
    """Euler circuit on three bits with per-bit omit, write 0 or write 1."""
    labels = list(product((-1, 0, 1), repeat=3))
    cursor, path = {}, []
    stack = [((0, 0, 0), None)]
    while stack:
        state, incoming = stack[-1]
        i = cursor.get(state, 0)
        if i == len(labels):
            stack.pop()
            if incoming is not None:
                path.append(incoming)
        else:
            edge = labels[i]
            cursor[state] = i + 1
            dest = tuple(x if y == -1 else y for x, y in zip(state, edge))
            stack.append((dest, edge))

    frames = [({}, (3,))]
    for mode in range(3):
        gate = 0
        for edge in reversed(path):
            edits = {i: v for i, v in enumerate(edge) if v != -1}
            gate = edits.get(0, gate)
            if mode == 0:
                frames.append((edits, (3,)))
            elif mode == 1:
                frames.extend([(edits, ()), ({}, (3,))])
            else:
                frames.append((dict(reversed(edits.items())), (3, 1-gate, 3)))
    frames.extend([({0: 1}, (3,)), ({2: 1}, (3,)), ({0: 0}, (3,))])
    # The first effective update must survive all 127 later silent edits.
    frames.append(({1: 1}, ()))
    frames.extend(({0: i % 2}, ()) for i in range(1, 126))
    frames.extend([({2: 0}, ()), ({0: 0}, ())])
    frames.append(({}, (3, 2, 0, 1, 3)))
    return frames


def _code(x):
    if x is None:
        return 7
    if type(x) is int:
        return x % 997
    if type(x) is bytes:
        return 2 * sum(x)
    return 2 * sum(map(ord, x)) + 1


def _random_case(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    # Five layers of eight questions. Only the answers choose the live edges.
    routes = tuple((pick(8), pick(8), pick(23), pick(23)) for _ in range(40))

    def compute(q, read, ask):
        if q < 8:
            return read(q)
        base = (q // 8 - 1) * 8
        left, right, i, j = routes[q]
        x = ask(base + left)
        gate = read((i + _code(x)) % 23)
        y = ask(base + right) if _code(gate) % 2 else read(j)
        if q % 3 == 0:
            return y
        if q % 3 == 1:
            return read((j + _code(y)) % 23)
        return (_code(x) + 3 * _code(y) + _code(read(i))) % 17

    initial = tuple(_VALUES[pick(len(_VALUES))] for _ in range(23))
    frames = []
    for t in range(72):
        start, step = pick(23), 1 + pick(22)
        width = (1, 0, 2, 7, 23, 1, 3, 0)[t % 8]
        edits = {(start + j*step) % 23: _VALUES[pick(len(_VALUES))] for j in range(width)}
        requested = tuple(pick(40) for _ in range(pick(8)))
        if t % 3 == 0:
            requested = (39, *requested, 39)
        frames.append((edits, requested))
    frames.append(({}, tuple(reversed(range(40)))))
    return f"random-{seed}", initial, 40, compute, frames


def _cases():
    yield "empty", (), 0, _constant, [({}, ()), ({}, ())]
    yield "no-questions", (None,), 0, _constant, [({0: b""}, ()), ({0: ""}, ())]
    yield "constants", (), 5, _constant, [({}, ()), ({}, (4, 0, 3, 1, 2, 0)), ({}, (1,))]
    yield "example", (2, 7, 0), 3, _example, [
        ({}, (2,)), ({0: 6}, ()), ({2: 1}, (2, 0, 2)), ({2: 0}, (2,)),
    ]
    yield "switch", (2, 2, 0), 6, _switch, [
        ({}, (5,)), ({2: 1}, (5,)), ({1: 7}, (5, 3, 4, 5)),
        ({0: 4}, ()), ({2: 0}, (2, 5, 1)), ({1: 6, 2: 1}, (4, 5, 3)),
    ]
    yield "kind", (5, 5, 0), 3, _kind, [
        ({}, (2,)), ({2: 1}, (2,)), ({1: 7}, (2,)), ({0: 7, 2: 0}, (1, 2)),
        ({0: 9}, (2,)),
    ]
    yield "join", (0, 3), 4, _join, [
        ({0: 1, 1: 4}, ()), ({}, (2, 3)), ({0: 3, 1: 6}, (0, 2, 3)),
        ({1: 9}, (1,)), ({}, (3, 2)),
        ({1: 4, 0: 1}, (3, 2, 0, 1, 2)),
    ]
    frames = [({}, (4, 2, 3, 0)), ({0: 1}, (4, 2)), ({2: "x"}, ())]
    frames.extend(({6: i}, (0,)) for i in range(17))
    frames.extend([({4: "changed"}, (3, 2, 3, 0, 4)), ({2: None}, (2, 3, 4))])
    frames.extend(({2: value, 5: i}, (6, 2, 4, 5, 3, 2, 7)) for i, value in enumerate(_VALUES))
    text = "the same characters in a new object"
    blob = text.encode()
    frames.extend([({1: text, 2: blob}, (2, 0, 1)),
                   ({2: bytes(bytearray(blob)), 1: blob.decode()}, (2, 0, 1)),
                   ({0: 0}, (2, 3, 4, 1, 0))])
    yield "types", (0, b"x", b"x", "other", "text", 0, None), 8, _typed, frames

    boundary = (0, 7, 8, 15, 16, 29, 30, 31, 32, 63, 64, 127, 128, 255, 256)
    sweep = tuple(73 * i % 257 for i in range(193))
    yield "wide", (*range(257), 0), 260, _wide, [
        ({257: 256, 0: 9}, (259, 258, 257, 0, 256, 259)),
        ({i: -i - 1 for i in reversed(boundary)}, (257, 258, 259)),
        ({i: i for i in range(257)}, ()), ({257: 128}, (259, 128, 258)),
        ({128: 7, 256: 0}, (256, 259, 258, 257, 259)),
        ({}, sweep + sweep[:7]),
    ]

    frames = []
    for block in range(48, 0, -1):
        edits = {} if block == 48 else {block + 1: 0}
        edits[block] = 1
        frames.append((edits, (23 * block,)))
    frames.extend([({1: 0, 0: 7}, (1104, 1, 0)), ({48: 1}, (1104, 1081, 1104))])
    yield "ladder", (0,) * 49, 1105, _ladder, frames
    yield "tour", (0, 0, 0), 4, _bits, _tour()
    yield _random_case(1)
    yield _random_case(2)


def _check_output(where, expected, actual):
    if type(actual) is not tuple:
        raise AssertionError(f"{where} expected plain tuple, got {type(actual).__name__}")
    if len(actual) != len(expected):
        raise AssertionError(f"{where} expected {len(expected)} answers, got {len(actual)}")
    for i, (want, got) in enumerate(zip(expected, actual)):
        if type(want) is not type(got) or want != got:
            raise AssertionError(f"{where} slot {i} expected {type(want).__name__} "
                                 f"{ascii(want)}, got {type(got).__name__} {ascii(got)}")


def _check_edits(where, edits, prior):
    if len(edits) != len(prior) or any(
        k is not key or v is not value
        for (k, v), (key, value) in zip(edits.items(), prior)
    ):
        raise AssertionError(f"{where} caller's edits changed")


def _bind(make, history, name, initial, count, compute):
    oracle = reference(initial, count, compute)
    try:
        engine = make(initial, count, compute)
    except Exception as exc:
        raise AssertionError(f"{name} factory raised {type(exc).__name__}") from exc
    index = 0

    def step(edits, requests, reused=False):
        nonlocal index
        where = f"{name} frame {index}"
        index += 1
        prior = tuple(edits.items())
        expected = oracle.apply(edits, requests)
        try:
            actual = engine.apply(edits, requests)
        except Exception as exc:
            raise AssertionError(f"{where} apply raised {type(exc).__name__}") from exc
        _check_edits(where, edits, prior)
        _check_output(where, expected, actual)
        history.append((where, expected, actual, None if reused else edits, prior))

    return step


def _interleave(make, history):
    args = ((1, 2, 3), 4, _Alias())
    left = _bind(make, history, "left", *args)
    scratch = {1: 5}
    left(scratch, (3, 2, 0, 2), True)
    scratch.clear()
    scratch[0] = 9
    guard = tuple(scratch.items())
    right = _bind(make, history, "right", *args)
    right({}, (0, 3, 1, 0))
    left({}, (1, 0, 3))
    _check_edits("reused left", scratch, guard)
    for label, step, updates, requests in (
        ("right", right, {0: 4}, (2,)),
        ("left", left, {2: 8}, (3, 1, 3)),
        ("right", right, {1: 0, 2: 7}, ()),
        ("left", left, {0: 3, 1: 6}, (1, 2, 2, 0)),
    ):
        scratch.clear()
        scratch.update(updates)
        step(scratch, requests, True)
        scratch.clear()
        scratch[0] = 9
        guard = tuple(scratch.items())
        step({}, (3, 1, 0))
        _check_edits(f"reused {label}", scratch, guard)
    fresh = _bind(make, history, "fresh", *args)
    fresh({}, (0, 1, 3, 2, 3))
    # Same inputs, count and requests, different computation.
    other = _bind(make, history, "other", args[0], 4, _join)
    other({}, (0, 1, 3, 2, 3))
    other({0: 4}, (3, 2))
    left({}, (3,))
    right({}, (3,))
    _check_edits("reused after reset", scratch, guard)


def exercise(make):
    """Return the number of correct frames or raise a labelled AssertionError."""
    history = []
    _interleave(make, history)
    for name, initial, count, compute, frames in _cases():
        step = _bind(make, history, name, initial, count, compute)
        for edits, requests in frames:
            step(edits.copy(), requests)
    for where, expected, actual, edits, prior in history:
        _check_output("retained " + where, expected, actual)
        if edits is not None:
            _check_edits("retained " + where, edits, prior)
    return len(history)


def release_probe(make):
    """Advisory only. Did an acyclic test callback disappear on engine release?"""
    callback = _Alias()
    marker = ref(callback)
    engine = make((1, 2, 3), 4, callback)
    engine.apply({}, (3,))
    engine.apply({1: 5}, (3, 0))
    del callback, engine
    return marker() is None
