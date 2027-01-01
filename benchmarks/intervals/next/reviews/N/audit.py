"""Compare two interval engines with direct five-color palette semantics."""

from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys


class Opaque:
    __slots__ = ("raw",)
    __hash__ = None

    def __init__(self, raw):
        object.__setattr__(self, "raw", raw)

    def forbidden(self, *args):
        raise AssertionError("operation on an opaque value")

    __setattr__ = __delattr__ = __eq__ = __ne__ = __lt__ = __le__ = forbidden
    __gt__ = __ge__ = __bool__ = __repr__ = __iter__ = __getitem__ = forbidden


ID = (0, 1, 2, 3, 4)
EMPTY = Opaque(ID)
SWAP = (1, 0, 2, 3, 4)
ROTATE = (1, 2, 3, 4, 0)


def join(left, right):
    colors = tuple(right.raw[x] for x in left.raw)
    if colors == left.raw:
        return left
    if colors == right.raw:
        return right
    return EMPTY if colors == ID else Opaque(colors)


def scan(piece, offset, state):
    assert type(piece) is tuple and piece and type(offset) is type(state) is int
    result = EMPTY
    for pos, item in enumerate(piece, offset):
        state, mapping = item.raw[state]
        delta = pos % 5
        aligned = mapping[delta:] + mapping[:delta]
        result = join(result, Opaque(tuple((x - delta) % 5 for x in aligned)))
    return state, result


def literal(items, lo, hi, state):
    # Follow the five swatches separately, without composing summaries.
    colors = list(ID)
    for pos in range(lo, hi):
        state, mapping = items[pos].raw[state]
        for i, c in enumerate(colors):
            colors[i] = (mapping[(c + pos) % 5] - pos) % 5
    return state, tuple(colors)


def repeated(item, pos, count, state):
    # The independent machine has one state per (controller, swatch) pair.
    # Square its complete table. Every transition uses the original position.
    table = [5 * q + (mapping[(c + pos) % 5] - pos) % 5
             for q, mapping in item.raw for c in ID]
    points = [5 * state + c for c in ID]
    while count:
        if count & 1:
            points = [table[p] for p in points]
        count >>= 1
        if count:
            table = [table[p] for p in table]
    end = points[0] // 5
    assert all(p // 5 == end for p in points)
    return end, tuple(p % 5 for p in points)


def verify(tag, got, expected):
    if expected is None:
        assert got is None, tag
        return
    assert type(got) is tuple and len(got) == 2, tag
    state, result = got
    assert type(state) is int and type(result) is Opaque, tag
    values = result.raw
    assert type(values) is tuple and all(type(x) is int for x in values), tag
    if (state, values) != expected:
        raise AssertionError((tag, "expected", expected, "got", (state, values)))


class Audit:
    def __init__(self, base, make, name, items, width):
        self.name = name
        self.rows = list(items)
        args = items, scan, join, EMPTY
        options = dict(width=width, states=len(items[0].raw))
        self.engines = (("base", base(*args, **options)),
                        ("candidate", make(base, *args, **options)))
        self.counts = Counter()
        self.saved = []

    def call(self, op, *args):
        self.counts[op] += 1
        if op == "query":
            expected = literal(self.rows, *args)
        elif op == "repeat":
            expected = repeated(self.rows[args[0]], *args)
        else:
            expected = None
            if op == "replace":
                for pos, item in args[0]:
                    self.rows[pos] = item
        for name, view in self.engines:
            tag = self.name, name, op, self.counts[op]
            got = getattr(view, op)(*args)
            verify(tag, got, expected)
            if expected is not None:
                self.saved.append((tag, got, expected))

    def finish(self):
        for entry in self.saved:
            verify(*entry)
        print(self.name, sum(self.counts.values()), "requests per engine",
              dict(self.counts), len(self.saved), "retained replies checked")


def ordinary(base, make):
    rng = Random(1)
    options = tuple(Opaque(((0, m),)) for m in
                    (ID, SWAP, ROTATE, (0, 2, 3, 1, 4), (1,) * 5))
    rows = [rng.choice(options[:4]) for _ in range(53)]
    rows[1], rows[2], rows[7] = options[0], options[1], options[-1]
    test = Audit(base, make, "workshop", tuple(rows), 4)
    call = test.call

    # Cross the same split with shifting boundaries and a clipped last block.
    for lo in range(20):
        for hi in range(36, 51):
            call("query", lo, hi, 0)
    call("query", 0, 53, 0)
    # A constant mapping at 7 conceals edits in its left sibling. Removing
    # it later must expose those updates, even if a parent kept its object.
    before = literal(test.rows, 0, 53, 0)
    leaf = literal(test.rows, 0, 4, 0)
    call("replace", ((1, options[3]), (1, options[2]), (2, options[1])))
    assert literal(test.rows, 0, 4, 0) != leaf and literal(test.rows, 0, 53, 0) == before
    call("query", 0, 53, 0)
    call("replace", ((7, options[0]),))
    assert literal(test.rows, 0, 53, 0) != before
    call("query", 0, 53, 0)
    call("query", 1, 52, 0)
    call("repeat", 52, (1 << 63) - 1, 0)
    call("replace", ((52, options[2]), (52, options[1]), (50, options[2])))
    call("replace", ((49, options[0]), (51, options[3])))
    call("query", 52, 53, 0)
    call("repeat", 52, 513, 0)
    call("query", 8, 53, 0)
    call("query", 53, 53, 0)
    call("replace", ())
    call("clear")

    for _ in range(144):
        op = rng.randrange(10)
        if op < 5:
            lo, hi = sorted((rng.randrange(54), rng.randrange(54)))
            call("query", lo, hi, 0)
        elif op < 7:
            call("repeat", rng.randrange(53), rng.randrange(90), 0)
        elif op < 9:
            call("replace", tuple((rng.randrange(53), rng.choice(options))
                                  for _ in range(rng.randrange(1, 8))))
        else:
            call("clear")
    test.finish()


def adversarial(base, make):
    # At position five the first two phases compose to (0,1,3,2,2).
    # The entrance from 2 is fixed by a whole turn but changes on half a turn.
    first = ((1, (2, 1, 0, 3, 4)), (0, (3, 1, 0, 2, 2)),
             (0, (0, 1, 0, 1, 0)))
    second = ((1, SWAP), (2, (0, 2, 1, 3, 4)), (0, ID))
    tail = tuple((i - 1, ROTATE if i % 2 else SWAP) for i in range(3, 21))
    a, b = Opaque(first + tail), Opaque(second + tail)
    test = Audit(base, make, "rotations", (a,) * 516, 7)
    call = test.call
    huge = (1 << 63) - 1
    assert repeated(a, 5, 1, 2) == repeated(a, 5, 3, 2)
    assert repeated(a, 5, 4, 2)[1] != repeated(a, 5, 3, 2)[1]
    # Short walks from 11 enter the path from 10 before reaching its cycle.
    for s in (0, 2, 3, 1, 10, 11, 20):
        for n in (0, 1, 2, 3, 4, 5, 6, 8, 9, 31, huge, huge - 1):
            call("repeat", 5, n, s)
    call("query", 0, 516, 20)
    call("query", 5, 20, 1)
    before = literal(test.rows, 5, 20, 1)
    call("replace", ((5, b), (5, a)))
    call("query", 5, 20, 1)
    call("repeat", 5, huge, 20)
    call("replace", ((5, b), (5, a), (5, b)))
    assert literal(test.rows, 5, 20, 1)[0] != before[0]
    call("query", 5, 20, 1)
    call("query", 0, 516, 20)
    for n in (2, 3, 4, 7, 8, 9, 12, 15, 16, 18, 19, 21, 31, 32, 64, 129):
        call("repeat", 5, n, 20)
    # A three-step cycle avoids an immediate square certificate.
    rng = Random(2)
    for step in range(270):
        call("repeat", 5, rng.randrange(1 << 62, 1 << 63), step % 3)
    call("repeat", 5, huge, 20)
    for i in range(516):
        call("repeat", i, 1, 20)
    call("repeat", 5, huge, 20)
    call("clear")
    call("query", 5, 20, 1)
    call("repeat", 5, huge, 20)
    call("replace", ((5, a),))
    call("repeat", 5, huge, 20)
    call("query", 5, 5, 20)
    test.finish()


def load(module_name, path):
    spec = spec_from_file_location(module_name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3:
        raise SystemExit("Usage: python3 -B audit.py INTERVAL_PY CANDIDATE_PY")
    base = load("original_interval", sys.argv[1]).Interval
    make = load("tested_candidate", sys.argv[2]).make
    ordinary(base, make)
    adversarial(base, make)
    print("PASS for these palette sequences only. Other callback algebras remain untested.")
