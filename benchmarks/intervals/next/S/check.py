"""Small differential and callback-count checks. Pass the trusted interval.py."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from pathlib import Path
from random import Random
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


candidate = load("candidate", Path(__file__).with_name("candidate.py"))


class Box:
    __slots__ = ("value",)

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("inspected an opaque object")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = __hash__ = forbidden
    __iter__ = __len__ = __bool__ = __setattr__ = forbidden


def unpack(pair):
    assert type(pair) is tuple and len(pair) == 2 and type(pair[0]) is int
    if pair[1] is None:
        return pair[0], None
    assert type(pair[1]) is Box
    return pair[0], pair[1].value


def engines(base, items, scan, join, zero, w, states):
    return (candidate.make(base, items, scan, join, zero, width=w, states=states),
            base(items, scan, join, zero, width=w, states=states))


def traces(base, states, n, w, seed):
    rng = Random(seed)
    data = [Box(rng.randrange(5)) for _ in range(n)]
    zero = Box(())

    def scan(piece, offset, state):
        assert piece and type(piece) is tuple
        events = []
        for i, obj in enumerate(piece, offset):
            if obj.value:
                events.append((i, obj.value, state))
            state = (3 * state + i + obj.value + 1) % states
        return state, Box(tuple(events)) if events else zero

    def join(a, b):
        return Box(a.value + b.value)

    views = engines(base, tuple(data), scan, join, zero, w, states)
    saved = []

    def ask(lo, hi, q, repeat=False):
        indices = [lo] * hi if repeat else range(lo, hi)
        state, log = q, []
        for i in indices:
            x = data[i].value
            if x != 0:
                log.append((i, x, state))
            state = (state * 3 + x + i + 1) % states
        expected = state, tuple(log)
        for view in views:
            reply = view.repeat(lo, hi, q) if repeat else view.query(lo, hi, q)
            assert unpack(reply) == expected
            if len(indices) == 0:
                assert reply[1] is zero
            if len(saved) < 32 or rng.randrange(43) == 0:
                saved.append((reply, expected))

    def replace(edits):
        for view in views:
            assert view.replace(edits) is None
        for i, v in edits:
            data[i] = v

    ask(0, n, 0)
    if seed == 1:
        for i in range(n + 1):
            for j in range(i, n + 1):
                ask(i, j, (i + j) % states)
    if n >= 8 * w:
        # Repair a proper descendant first, then consume the saved root.
        replace(((0, Box(2)), (0, Box(7)), (1, data[1])))
        ask(0, 2 * w, 0)
        ask(0, n, 0)
        for _ in range(360):
            op, q = rng.randrange(16), rng.randrange(states)
            if op == 0:
                for view in views:
                    assert view.clear() is None
            elif op < 4:
                p = rng.randrange(n)
                edits = tuple((rng.randrange(n), Box(rng.randrange(5)))
                              for _ in range(rng.randrange(6)))
                replace(edits + ((p, Box(2)), (p, Box(data[p].value))))
            elif op < 8:
                ask(rng.randrange(n), rng.randrange(40), q, True)
            elif op < 10:
                ask(0, n, q)
            else:
                i, j = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
                ask(i, j, q)
    replace(())
    for reply, expected in saved:
        assert unpack(reply) == expected


def orbits(base):
    # Multiple components, starting phases and transient paths. Each step
    # contributes an affine map modulo 997. None denotes its identity.
    graph = (3, 0, 1, 4, 5, 6, 3, 1, 8, 10, 9, 10, 11)
    size = len(graph)
    common = Box(0)
    data = [common, common, Box(5)]

    def step(i, state, item):
        shift = (item.value + i) % size
        out = (graph[(state + shift) % size] - shift) % size
        return out, (1 + (state + shift) % 5, 3 * i + item.value + 2 * state)

    def join(a, b):
        if a is None or b is None:
            return b if a is None else a
        m, t = a.value
        u, v = b.value
        pair = (m * u % 997, (t * u + v) % 997)
        return None if pair == (1, 0) else Box(pair)

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        total = None
        for i, item in enumerate(piece, offset):
            state, pair = step(i, state, item)
            total = join(total, None if pair == (1, 0) else Box(pair))
        return state, total

    # Independent transfer table stores images of 0 and 1, and squares
    # every state at once. No orbit detection or callback composition.
    def apply(table, q, x, y):
        out, a, b = table[q]
        return out, (a + (b - a) * x) % 997, (a + (b - a) * y) % 997

    def powers(i):
        table = []
        for q in range(size):
            r, (m, t) = step(i, q, data[i])
            table.append((r, t, (t + m) % 997))
        levels = [table]
        for _ in range(62):
            table = [apply(table, *row) for row in table]
            levels.append(table)
        return levels

    views = engines(base, tuple(data), scan, join, None, 1, size)
    saved = []
    for index in (0, 1, 2, 0):
        if index == 2:
            data[0] = Box(11)
            for view in views:
                assert view.replace(((0, Box(1)), (0, data[0]))) is None
        levels = powers(index)
        for count in (0, 1, 7, 8, 11, 1 << 62, 2**63 - 1, 10**14 + 3, 2, 9, 17):
            for q in range(size):
                result = q, 0, 1
                for k in range(count.bit_length()):
                    if count >> k & 1:
                        result = apply(levels[k], *result)
                r, x, y = result
                expected = r, None if (x, y) == (0, 1) else ((y - x) % 997, x)
                for view in views:
                    reply = view.repeat(index, count, q)
                    assert unpack(reply) == expected
                    saved.append((reply, expected))
    for view in views:
        assert view.clear() is None
    for reply, expected in saved:
        assert unpack(reply) == expected


def queue_and_capacity(base):
    def tags(piece, offset, q):
        return q, tuple(type(x) for x in piece)

    # Five leaves, two depths. Toggle equal but type-distinct inputs for
    # every subset, with changes at both depths arriving shallow first.
    data = [1] * 13
    views = engines(base, tuple(data), tags, tuple.__add__, (), 3, 1)
    for mask in range(32):
        edits = []
        for b in reversed(range(5)):
            if mask & (1 << b):
                i = b * 3
                data[i] = 1 if data[i] is True else True
                edits.append((i, data[i]))
        for view in views:
            assert view.replace(tuple(edits)) is None
            assert view.query(0, 13) == (0, tuple(map(type, data)))
            assert view.query(2, 11) == (0, tuple(map(type, data[2:11])))

    # The same object occurs at 131 offsets. A long transient reaches a
    # terminal state, including requests shorter than the discovered route.
    def scan(piece, offset, q):
        total = 0
        for i in range(offset, offset + len(piece)):
            total += i + q
            q = min(q + 1, 30)
        return q, total

    views = engines(base, (Box(0),) * 131, scan, int.__add__, 0, 4, 31)
    requests = [(0, c, 0) for c in (8, 13, 29, 30, 31, 2**63 - 1, 9, 7)]
    requests += [(0, c, 4) for c in range(2, 143)]
    requests += [(i, 2, 11) for i in range(131)] + [(0, 55, 5)]
    for i, count, state in requests:
        d = min(count, 30 - state)
        total = i * count + d * state + d * (d - 1) // 2 + (count - d) * 30
        for view in views:
            assert view.repeat(i, count, state) == (state + d, total)


def clipped_cuts(base):
    # Ninety-seven blocks with a one-item last block. Reach multiple
    # split levels from both sides, preserving order across two engines.
    data = tuple(range(193))
    streams = (data, data[::-1])
    views = [candidate.make(base, items, lambda p, i, q: (q, p), tuple.__add__, (), width=2)
             for items in streams]
    for mid in (128, 64, 32, 96, 160, 192):
        for d in range(32):
            lo, hi = mid - 32 + d, min(len(data), mid + 1 + (13 * d) % 32)
            for view, items in zip(views, streams):
                assert view.query(lo, hi) == (0, items[lo:hi])
        assert views[0].clear() is None
        assert views[0].query(0, len(data)) == (0, data)


def monoids(base):
    # Exhaust all associative tables on three tokens with identity 0.
    # The oracle cycles the joint (state, token) space using table indices.
    tokens = tuple(map(Box, range(3)))
    successor = (0, 1, 3, 4, 2, 2, 5, 8, 7)
    emit = (1, 2, 1, 2, 1, 2, 2, 2, 1)
    checked = 0
    for a, b, c, d in product(range(3), repeat=4):
        table = ((0, 1, 2), (1, a, b), (2, c, d))
        if any(table[table[i][j]][k] != table[i][table[j][k]]
               for i, j, k in product(range(3), repeat=3)):
            continue
        checked += 1

        def join(x, y, table=table):
            return tokens[table[x.value][y.value]]

        def scan(piece, offset, q, table=table):
            total = 0
            for _ in piece:
                q, total = successor[q], table[total][emit[q]]
            return q, tokens[total]

        views = engines(base, (Box(2),), scan, join, tokens[0], 1, len(successor))
        for state in range(len(successor)):
            seen, path = {}, []
            q, v = state, 0
            while (q, v) not in seen:
                seen[q, v] = len(path)
                path.append((q, v))
                q, v = successor[q], table[v][emit[q]]
            start = seen[q, v]
            for count in (0, 2, 7, 8, 9, 1 << 62, 2**63 - 1, 123456789):
                pos = count if count < start else start + (count - start) % (len(path) - start)
                for view in views:
                    assert unpack(view.repeat(0, count, state)) == path[pos]
    return checked


def extrema(base, factory, fresh=False, static=False):
    meter = [0, 0, 0, 0]
    items = tuple(Box(i) for i in range(256))

    def scan(piece, offset, state):
        meter[0] += 1
        meter[1] += len(piece)
        pos = min(range(len(piece)), key=lambda i: piece[i].value)
        return state, Box((piece[pos].value, offset + pos))

    def join(a, b):
        meter[2] += 1
        if a is None or b is None:
            return a if b is None else b
        meter[3] += 1
        winner = a if a.value <= b.value else b
        return Box(winner.value) if fresh else winner

    view = factory(items, scan, join, None, width=2 if static else 4)

    def expect(i, j, answer):
        response = view.query(i, j)
        assert unpack(response) == (0, (answer, answer))
        return response

    root = expect(0, 256, 0)
    initial = tuple(meter)
    if factory is not base and not static:
        pairs = {id(pair) for pair in view.tree[1:]}
        assert len(pairs) == (127 if fresh else 64)
    if static:
        for i in range(32):
            expect(2 * i, 254, 2 * i)
        expect(0, 252, 0)
        expect(4, 256, 4)
    else:
        view.replace(((255, Box(300)),))
        expect(0, 256, 0)
    warm = tuple(meter)
    meter[:] = [0] * 4
    if static:
        for i in range(1, 17):
            for j in range(3, 19):
                expect(2 * i, 256 - 2 * j, 2 * i)
    else:
        for i in range(16):
            view.replace(((4 * (2 * i + 1), Box(500 + i)),))
            reply = expect(0, 256, 0)
            if factory is not base and not fresh:
                assert reply is root
    sample = tuple(meter)
    view.replace(((2, Box(1000)),))
    expect(2, 250, 3)
    return initial, warm, sample


def turns(factory, projection):
    meter = [0, 0, 0, 0]

    def scan(piece, offset, state):
        meter[0] += 1
        meter[1] += len(piece)
        return (state + len(piece)) % 17, 1 if projection else len(piece)

    def join(a, b):
        meter[2] += 1
        meter[3] += int(a != 0 and b != 0)
        return (a or b) if projection else a + b

    view = factory((Box(2),), scan, join, 0, states=17)
    count = 2**63 - 1
    assert view.repeat(0, count) == (count % 17, 1 if projection else count)
    first = tuple(meter)
    meter[:] = [0] * 4
    for q in range(17):
        assert view.repeat(0, count, q) == ((q + count) % 17, 1 if projection else count)
    return first, tuple(meter)


def main(base):
    for states in (1, 5):
        for width in (1, 2, 3, 5):
            for n in (0, 1, 2, 3, 5, 7, 8, 9, 13, 17, 23, 29):
                traces(base, states, n, width, 1)
            traces(base, states, 47, width, 2)
    orbits(base)
    queue_and_capacity(base)
    clipped_cuts(base)
    print("Three-token monoids checked", monoids(base))
    print("Counts per sample = scans, items, joins, joins with two nonempty inputs")
    for title, factory in (("original", base), ("candidate", lambda *a, **k: candidate.make(base, *a, **k))):
        print(title, "first / warmup including first / sample")
        for name, fresh, static in (("winner", False, False), ("copy", True, False),
                                    ("cross", False, True)):
            print(name, extrema(base, factory, fresh, static))
        print(title, "first / following 17")
        print("sum", turns(factory, False))
        print("projection", turns(factory, True))
    print("All differential checks passed")


if __name__ == "__main__":
    main(load("reference", sys.argv[1]).Interval)
