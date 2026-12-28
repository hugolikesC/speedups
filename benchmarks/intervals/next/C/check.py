"""Differential checks against the reviewed interval.py supplied on the CLI."""

import importlib.util
from random import Random
import sys

from candidate import make


def load(path):
    spec = importlib.util.spec_from_file_location("reference", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Interval


class Box:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("opaque object inspected or modified")

    __eq__ = __lt__ = __bool__ = __iter__ = __repr__ = __setattr__ = forbidden


IDENTITY = Box((0, (0, 1, 2, 3)))


class Scan:
    __hash__ = None

    def __init__(self):
        self.calls = self.items = 0

    def __call__(self, piece, offset, q):
        assert type(piece) is tuple and piece
        assert type(offset) is int and type(q) is int
        self.calls += 1
        self.items += len(piece)
        total, colors = 0, [0, 1, 2, 3]
        for i, item in enumerate(piece, offset):
            graph, bias = item.value
            total += (i + 1) * (bias - 2 * q)
            j = (i + q + bias) % 4
            k = (j + 1 + q % 3) % 4
            colors[j], colors[k] = colors[k], colors[j]
            q = graph[q]
        return q, Box((total, tuple(colors)))


class Join:
    __hash__ = None

    def __init__(self):
        self.calls = 0

    def __call__(self, left, right):
        self.calls += 1
        a, p = left.value
        b, q = right.value
        return Box((a + b, tuple(p[i] for i in q)))


def unpack(pair):
    assert type(pair) is tuple and len(pair) == 2
    q, value = pair
    assert type(q) is int and type(value) is Box
    total, permutation = value.value
    assert type(total) is int and type(permutation) is tuple
    return q, total, permutation


def mixed(base, rng, n, width, states):
    def item():
        return Box((tuple(rng.randrange(states) for _ in range(states)), rng.randrange(11)))

    data = [item() for _ in range(n)]
    if n > 1:
        data[-1] = data[0]
    args = tuple(data), Scan(), Join(), IDENTITY
    a = base(*args, width=width, states=states)
    b = make(base, *args, width=width, states=states)
    scan, join = Scan(), Join()
    saved = []
    for turn in range(140):
        kind = rng.randrange(10)
        q = rng.randrange(states)
        if not n or kind < 5:
            lo, hi = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
            if kind == 0:
                lo, hi = 0, n
            expected = (q, IDENTITY) if lo == hi else scan(tuple(data[lo:hi]), lo, q)
            actual = b.query(lo, hi, q)
            assert unpack(actual) == unpack(a.query(lo, hi, q)) == unpack(expected)
            if lo == hi:
                assert actual[1] is IDENTITY
        elif kind < 8:
            i, count = rng.randrange(n), rng.randrange(60)
            end, result = q, IDENTITY
            for _ in range(count):
                end, part = scan((data[i],), i, end)
                result = join(result, part)
            actual = b.repeat(i, count, q)
            assert unpack(actual) == unpack(a.repeat(i, count, q)) == unpack((end, result))
        elif kind == 8 or turn % 3:
            i = rng.randrange(n)
            edits = [(rng.randrange(n), item()) for _ in range(rng.randrange(n + 1))]
            edits.extend(((i, data[i]), (i, item()), (i, item())))
            for j, value in edits:
                data[j] = value
            assert b.replace(tuple(edits)) is a.replace(tuple(edits)) is None
            continue
        else:
            assert b.clear() is a.clear() is None
            continue
        saved.append((actual, unpack(actual)))
    for reply, snapshot in saved:
        assert unpack(reply) == snapshot


def branches(base):
    # Two cycles, several entry points and a nontrivial path into each.
    graph = (1, 2, 3, 4, 2, 3, 5, 6, 9, 9, 8)
    x, y = Box((graph, 4)), Box((graph, 7))
    args = (x, y, x), Scan(), Join(), IDENTITY
    ref = base(*args, width=1, states=len(graph))
    obj = make(base, *args, width=1, states=len(graph))
    saved = []
    for edit in ((), ((2, y), (2, x), (0, y)), ((0, x),)):
        assert obj.replace(edit) is ref.replace(edit) is None
        for q in range(len(graph)):
            for count in ((1 << 63) - 1, 1 << 50, 10**12 + q, *range(18)):
                for i in (0, 2):
                    pair = obj.repeat(i, count, q)
                    assert unpack(pair) == unpack(ref.repeat(i, count, q))
                    saved.append((pair, unpack(pair)))
        assert unpack(obj.query(0, 3, 6)) == unpack(ref.query(0, 3, 6))
    assert obj.clear() is ref.clear() is None
    assert unpack(obj.repeat(0, 51, 3)) == unpack(ref.repeat(0, 51, 3))
    assert all(unpack(p) == frozen for p, frozen in saved)


def counts(base, candidate):
    cycle = Box((tuple(range(1, 31)) + (0,), 3))
    scan, join = Scan(), Join()
    build = (lambda *a, **kw: make(base, *a, **kw)) if candidate else base
    engine = build((cycle,), scan, join, IDENTITY, states=31)
    answers = [unpack(engine.repeat(0, (1 << 60) + 123, q)) for q in range(31)]
    print("Long runs", scan.calls, "scans and", join.calls, "joins")
    scan, join = Scan(), Join()
    engine = build((cycle,) * 256, scan, join, IDENTITY, states=31, width=8)
    answers.append(unpack(engine.query(0, 256)))
    print("Cold whole range", scan.calls, "scans covering", scan.items, "items and", join.calls, "joins")
    scan.calls = scan.items = join.calls = 0
    assert engine.replace(((145, Box((cycle.value[0], 6))),)) is None
    answers.append(unpack(engine.query(0, 256)))
    print("After one edit", scan.calls, "scans covering", scan.items, "items and", join.calls, "joins")
    return answers


def main(base):
    for seed in (1, 2):
        rng = Random(seed)
        for dims in ((0, 1, 3), (1, 4, 2), (15, 1, 5), (41, 3, 1), (68, 7, 9)):
            mixed(base, rng, *dims)
    branches(base)
    empty = make(base, (None,), lambda p, i, q: (q, None), lambda a, b: None, None)
    assert empty.repeat(0, (1 << 63) - 1) == (0, None)
    print("Reference")
    reference = counts(base, False)
    print("Candidate")
    assert counts(base, True) == reference
    print("All differential checks passed.")


if __name__ == "__main__":
    main(load(sys.argv[1]))
